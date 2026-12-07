"""Service orchestrating Stage 1 LangGraph ops runs, shared AI ledger calls, drafts, approvals, and export."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Literal

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from sqlalchemy import delete, desc, select
from sqlalchemy.orm import Session

from app.agents.event_plan_graph import AiNodeCallResult, build_event_plan_graph
from app.core.config import Settings, settings as default_settings
from app.db.models import (
    AiCallLedgerRow,
    AiFeatureCacheRow,
    OpsAuditLogRow,
    OpsDraftRow,
    OpsRunRow,
    OpsRunStepRow,
)
from app.domain.briefing import (
    calculate_cost_usd_krw,
    estimate_max_reservation_usd_krw,
)
from app.domain.ops_docs import (
    InvalidStatusTransitionError,
    assert_valid_transition,
    extract_draft_free_text_fields,
)
from app.domain.ops_policy import (
    OpsEventConfig,
    OpsPolicy,
    PolicyViolation,
    RewardComputation,
    ScheduledEventRef,
    compute_reward_table,
    load_ops_policy,
    validate_ops_event_config,
)
from app.repositories.ai_repository import (
    AiRepository,
    BriefingInProgressError,
    BudgetExceededError,
)
from app.schemas.ops_runs import (
    OpsApplyRequest,
    OpsApplyResult,
    OpsAuditLogItem,
    OpsDecisionRequest,
    OpsDraftContent,
    OpsDraftSaveRequest,
    OpsDraftVersionItem,
    OpsRenderedDocuments,
    OpsRunContextSnapshot,
    OpsRunCreateRequest,
    OpsRunDetailResponse,
    OpsRunListResponse,
    OpsRunStepItem,
    OpsRunSummaryItem,
    OpsSimulateRequest,
    OpsSimulateResponse,
)
from app.services.ai_provider import (
    AnthropicBriefingProvider,
    BriefingProvider,
    ProviderCallError,
    ProviderTimeoutError,
)
from app.services.ai_service import AiBriefingService, AiServiceError
from app.services.datalab_client import DataLabClient
from app.services.mock_ops_service import MockOpsService
from app.services.trend_service import TrendService


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class _OpsRunRuntime:
    """Concrete EventPlanRuntime binding DB persistence, shared AI ledger, TrendService, and MockOpsService."""

    def __init__(
        self,
        db: Session,
        *,
        cfg: Settings,
        policy: OpsPolicy,
        provider: BriefingProvider | None,
        trend_service: TrendService,
        mock_ops_service: MockOpsService,
    ) -> None:
        self.db = db
        self.cfg = cfg
        self.policy = policy
        self._provider = provider
        self.ai_repo = AiRepository(db)
        self.ai_service = AiBriefingService(db, cfg=cfg, provider=provider)
        self.trend_service = trend_service
        self.mock_ops_service = mock_ops_service

    def _resolve_provider(self) -> BriefingProvider | None:
        if self._provider is not None:
            return self._provider
        if self.cfg.anthropic_api_key is None:
            return None
        key = self.cfg.anthropic_api_key.get_secret_value().strip()
        if not key:
            return None
        return AnthropicBriefingProvider(
            api_key=key,
            timeout_seconds=self.cfg.ai_timeout_seconds,
        )

    def _get_run_row(self, run_id: str) -> OpsRunRow:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")
        return row

    def get_request(self, run_id: str) -> OpsRunCreateRequest:
        row = self._get_run_row(run_id)
        return OpsRunCreateRequest.model_validate(json.loads(row.request_json))

    def get_status(self, run_id: str) -> str:
        return self._get_run_row(run_id).status

    def set_status(self, run_id: str, new_status: str) -> str:
        row = self._get_run_row(run_id)
        validated = assert_valid_transition(row.status, new_status)
        row.status = validated
        row.updated_at_utc = _utc_now()
        self.db.commit()
        return validated

    def set_rewrite_count(self, run_id: str, count: int) -> None:
        row = self._get_run_row(run_id)
        row.rewrite_count = count
        row.updated_at_utc = _utc_now()
        self.db.commit()

    def collect_context(
        self, run_id: str, request: OpsRunCreateRequest
    ) -> OpsRunContextSnapshot:
        snap = self.trend_service.load_snapshot(
            source_type=request.source_type,
            source_id=request.source_id,
            days=request.window_days,
        )
        metrics_by_id = {m.metric_id: m for m in snap.metrics}
        dau_m = metrics_by_id.get("dau")
        stage_m = metrics_by_id.get("stage_failure_rate")
        sup_m = metrics_by_id.get("currency_supply")
        sink_m = metrics_by_id.get("currency_sink")
        purch_m = metrics_by_id.get("purchase_amount_usd")

        baseline_dau = (
            dau_m.prev_7d_avg
            if dau_m and dau_m.prev_7d_avg is not None
            else (dau_m.latest_value if dau_m and dau_m.latest_value is not None else 100.0)
        )

        # Combine snapshot liveops schedule + already-applied mock_ops events
        existing: list[ScheduledEventRef] = [
            ScheduledEventRef(
                event_id=ev.liveops_id,
                event_kind=ev.event_kind,
                title=ev.title,
                start_day=ev.start_day,
                end_day=ev.end_day,
            )
            for ev in snap.liveops_events
        ]
        existing.extend(self.mock_ops_service.list_scheduled_event_refs())

        available_metric_ids = [
            m.metric_id for m in snap.metrics if m.available and m.latest_value is not None
        ]

        ctx = OpsRunContextSnapshot(
            snapshot_id=snap.snapshot_id,
            world_name=snap.world_name,
            latest_utc_date=snap.latest_utc_date,
            latest_day_index=snap.latest_day_index,
            window_days=snap.window_days,
            baseline_dau=round(float(baseline_dau), 2),
            latest_dau=dau_m.latest_value if dau_m else None,
            dau_avg_7d=dau_m.prev_7d_avg if dau_m else None,
            stage_failure_rate=stage_m.latest_value if stage_m else None,
            currency_supply=sup_m.latest_value if sup_m else None,
            currency_sink=sink_m.latest_value if sink_m else None,
            purchase_amount_usd=purch_m.latest_value if purch_m else None,
            available_metric_ids=available_metric_ids,
            existing_events=existing,
        )
        row = self._get_run_row(run_id)
        row.snapshot_id = snap.snapshot_id
        row.context_json = ctx.model_dump_json()
        row.updated_at_utc = _utc_now()
        self.db.commit()
        return ctx

    def get_context(self, run_id: str) -> OpsRunContextSnapshot:
        row = self._get_run_row(run_id)
        if not row.context_json:
            raise RuntimeError(f"Context missing for run '{run_id}'")
        return OpsRunContextSnapshot.model_validate(json.loads(row.context_json))

    def record_step(
        self,
        *,
        run_id: str,
        step: str,
        status: str,
        started_at_utc: str,
        ended_at_utc: str,
        duration_ms: int,
        ai_ledger_id: int | None = None,
        error_code: str | None = None,
    ) -> None:
        self.db.add(
            OpsRunStepRow(
                run_id=run_id,
                step=step,
                status=status,
                started_at_utc=started_at_utc,
                ended_at_utc=ended_at_utc,
                duration_ms=max(0, int(duration_ms)),
                ai_ledger_id=ai_ledger_id,
                error_code=error_code,
            )
        )
        self.db.commit()

    def save_draft(
        self,
        *,
        run_id: str,
        author: Literal["ai", "human"],
        content: OpsDraftContent,
        violations: list[PolicyViolation],
    ) -> int:
        existing_max = self.db.scalars(
            select(OpsDraftRow.version)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(desc(OpsDraftRow.version))
            .limit(1)
        ).first()
        next_version = (existing_max or 0) + 1
        self.db.add(
            OpsDraftRow(
                run_id=run_id,
                version=next_version,
                author=author,
                content_json=content.model_dump_json(),
                violations_json=json.dumps(
                    [v.model_dump(mode="json") for v in violations],
                    ensure_ascii=False,
                ),
                created_at_utc=_utc_now(),
            )
        )
        self.db.commit()
        return next_version

    def update_latest_draft_violations(
        self, run_id: str, violations: list[PolicyViolation]
    ) -> None:
        latest = self.db.scalars(
            select(OpsDraftRow)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(desc(OpsDraftRow.version))
            .limit(1)
        ).first()
        if latest is None:
            return
        latest.violations_json = json.dumps(
            [v.model_dump(mode="json") for v in violations],
            ensure_ascii=False,
        )
        self.db.commit()

    def get_latest_draft(self, run_id: str) -> tuple[int, str, OpsDraftContent] | None:
        latest = self.db.scalars(
            select(OpsDraftRow)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(desc(OpsDraftRow.version))
            .limit(1)
        ).first()
        if latest is None:
            return None
        return (
            latest.version,
            latest.author,
            OpsDraftContent.model_validate(json.loads(latest.content_json)),
        )

    def save_reward_table(self, run_id: str, table: RewardComputation) -> None:
        row = self._get_run_row(run_id)
        row.reward_table_json = table.model_dump_json()
        row.updated_at_utc = _utc_now()
        self.db.commit()

    def get_reward_table(self, run_id: str) -> RewardComputation:
        row = self._get_run_row(run_id)
        if not row.reward_table_json:
            raise RuntimeError(f"Reward table missing for run '{run_id}'")
        return RewardComputation.model_validate(json.loads(row.reward_table_json))

    def save_documents(self, run_id: str, docs: OpsRenderedDocuments) -> None:
        row = self._get_run_row(run_id)
        row.documents_json = docs.model_dump_json()
        row.updated_at_utc = _utc_now()
        self.db.commit()

    def save_apply_result(self, run_id: str, result: OpsApplyResult) -> None:
        row = self._get_run_row(run_id)
        row.apply_result_json = result.model_dump_json()
        row.updated_at_utc = _utc_now()
        self.db.commit()

    def record_audit(
        self, *, run_id: str, actor_label: str, action: str, note: str
    ) -> None:
        self.db.add(
            OpsAuditLogRow(
                run_id=run_id,
                actor_label=actor_label,
                action=action,
                note=note,
                created_at_utc=_utc_now(),
            )
        )
        self.db.commit()

    def call_ai(
        self,
        *,
        feature_type: str,
        target_id: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        prompt_version: str,
    ) -> AiNodeCallResult:
        # Enforce shared status (enabled + key + monthly budget remaining > 0)
        status = self.ai_service.get_status()
        if not self.cfg.ai_enabled:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "ai_disabled",
                "unavailable": True,
            }
        if not status.key_configured:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "ai_key_missing",
                "unavailable": True,
            }
        if status.budget.month_remaining_krw <= 0.0:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "budget_exceeded",
                "unavailable": True,
            }

        provider = self._resolve_provider()
        if provider is None:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "ai_key_missing",
                "unavailable": True,
            }

        reserved_usd, reserved_krw = estimate_max_reservation_usd_krw(
            system_prompt,
            user_prompt,
            max_tokens=self.cfg.ai_max_tokens,
            input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
            output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
            usd_krw_rate=self.cfg.usd_krw_rate,
        )

        # Reserve atomically via shared AiRepository.reserve_feature_call
        try:
            ledger = self.ai_repo.reserve_feature_call(
                feature_type=feature_type,
                target_id=target_id,
                provider=provider.provider_name,
                model=self.cfg.ai_model,
                prompt_version=prompt_version,
                reserved_usd=reserved_usd,
                reserved_krw=reserved_krw,
                usd_krw_rate=self.cfg.usd_krw_rate,
                monthly_cap_krw=self.cfg.ai_monthly_cap_krw,
            )
        except BudgetExceededError:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "budget_exceeded",
                "unavailable": True,
            }
        except BriefingInProgressError:
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": None,
                "error_code": "call_in_progress",
                "unavailable": False,
            }

        if isinstance(ledger, AiFeatureCacheRow):
            return {
                "ok": True,
                "raw_text": ledger.content_json,
                "ledger_id": None,
                "error_code": None,
                "unavailable": False,
            }

        try:
            result = provider.generate_briefing(
                model=self.cfg.ai_model,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                json_schema=json_schema,
                max_tokens=self.cfg.ai_max_tokens,
                effort="low",
            )
        except ProviderTimeoutError:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="timeout", error_code="provider_timeout"
            )
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": ledger.id,
                "error_code": "provider_timeout",
                "unavailable": False,
            }
        except ProviderCallError:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="provider_error"
            )
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": ledger.id,
                "error_code": "provider_error",
                "unavailable": False,
            }
        except Exception:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="unexpected_error"
            )
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": ledger.id,
                "error_code": "unexpected_error",
                "unavailable": False,
            }

        actual_usd: float | None = None
        actual_krw: float | None = None
        if result.input_tokens is not None and result.output_tokens is not None:
            actual_usd, actual_krw = calculate_cost_usd_krw(
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
                output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
                usd_krw_rate=self.cfg.usd_krw_rate,
            )

        if result.stop_reason in ("refusal", "max_tokens"):
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status="failed",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code=f"stop_{result.stop_reason}",
            )
            return {
                "ok": False,
                "raw_text": None,
                "ledger_id": ledger.id,
                "error_code": f"stop_{result.stop_reason}",
                "unavailable": False,
            }

        self.ai_repo.complete_feature_call(
            ledger=ledger,
            content_json=result.raw_text,
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            actual_usd=actual_usd,
            actual_krw=actual_krw,
        )
        return {
            "ok": True,
            "raw_text": result.raw_text,
            "ledger_id": ledger.id,
            "error_code": None,
            "unavailable": False,
        }

    def invoke_mock_ops_apply(
        self, *, run_id: str, idempotency_key: str, draft: OpsDraftContent
    ) -> tuple[int, str]:
        rec = self.mock_ops_service.apply_event(
            idempotency_key=idempotency_key,
            run_id=run_id,
            config=draft.config,
        )
        return rec.id, rec.applied_at_utc


class OpsRunService:
    """Application service for Stage 1 event plan runs backed by LangGraph + SqliteSaver."""

    def __init__(
        self,
        db: Session,
        *,
        cfg: Settings | None = None,
        provider: BriefingProvider | None = None,
        datalab_client: DataLabClient | None = None,
        policy: OpsPolicy | None = None,
    ) -> None:
        self.db = db
        self.cfg = cfg or default_settings
        self.policy = policy or load_ops_policy(self.cfg.foundation_dir / "ops_policy.json")
        self._provider = provider
        self.ai_service = AiBriefingService(db, cfg=self.cfg, provider=provider)
        self.trend_service = TrendService(
            db, cfg=self.cfg, provider=provider, datalab_client=datalab_client
        )
        self.mock_ops_service = MockOpsService(db, cfg=self.cfg)

    @contextmanager
    def _open_graph(self) -> Iterator[Any]:
        cp_path = Path(self.cfg.graph_checkpoint_path)
        if str(cp_path) != ":memory:":
            cp_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(cp_path), check_same_thread=False)
        try:
            saver = SqliteSaver(conn)
            runtime = _OpsRunRuntime(
                self.db,
                cfg=self.cfg,
                policy=self.policy,
                provider=self._provider,
                trend_service=self.trend_service,
                mock_ops_service=self.mock_ops_service,
            )
            graph = build_event_plan_graph(runtime, checkpointer=saver)
            yield graph
        finally:
            conn.close()

    def create_run(self, payload: OpsRunCreateRequest) -> OpsRunDetailResponse:
        run_id = f"RUN-{uuid.uuid4().hex[:12].upper()}"
        now = _utc_now()
        row = OpsRunRow(
            run_id=run_id,
            kind=payload.kind,
            status="collecting",
            request_json=payload.model_dump_json(),
            source_type=payload.source_type,
            source_id=payload.source_id,
            snapshot_id=None,
            rewrite_count=0,
            created_at_utc=now,
            updated_at_utc=now,
        )
        self.db.add(row)
        self.db.commit()

        config = {"configurable": {"thread_id": run_id}}
        initial_state = {
            "run_id": run_id,
            "status": "collecting",
            "rewrite_count": 0,
            "ai_unavailable": False,
            "has_violations": False,
            "latest_author": "none",
            "route_after_approval": "wait",
        }
        try:
            with self._open_graph() as graph:
                graph.invoke(initial_state, config=config)
        except Exception:
            # Clean up orphan run records so failed creation (e.g. 404 unknown source_id)
            # does not remain stuck in 'collecting' in ops_runs.
            self.db.rollback()
            self.db.execute(delete(OpsRunStepRow).where(OpsRunStepRow.run_id == run_id))
            self.db.execute(delete(OpsDraftRow).where(OpsDraftRow.run_id == run_id))
            self.db.execute(delete(OpsAuditLogRow).where(OpsAuditLogRow.run_id == run_id))
            self.db.execute(delete(OpsRunRow).where(OpsRunRow.run_id == run_id))
            self.db.commit()
            raise

        return self.get_run_detail(run_id)

    def save_human_draft(
        self, run_id: str, payload: OpsDraftSaveRequest
    ) -> OpsRunDetailResponse:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")
        try:
            assert_valid_transition(row.status, "validating")
        except InvalidStatusTransitionError as exc:
            raise AiServiceError(409, "invalid_status_transition", str(exc)) from exc

        config = {"configurable": {"thread_id": run_id}}
        with self._open_graph() as graph:
            graph.invoke(
                Command(
                    resume={
                        "action": "human_edit",
                        "actor_label": payload.actor_label,
                        "note": payload.note,
                        "content": payload.content.model_dump(mode="json"),
                    }
                ),
                config=config,
            )
        return self.get_run_detail(run_id)

    def simulate_rewards(
        self, run_id: str, payload: OpsSimulateRequest
    ) -> OpsSimulateResponse:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")
        request = OpsRunCreateRequest.model_validate(json.loads(row.request_json))
        ctx = (
            OpsRunContextSnapshot.model_validate(json.loads(row.context_json))
            if row.context_json
            else None
        )
        latest_draft_row = self.db.scalars(
            select(OpsDraftRow)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(desc(OpsDraftRow.version))
            .limit(1)
        ).first()
        latest_draft = (
            OpsDraftContent.model_validate(json.loads(latest_draft_row.content_json))
            if latest_draft_row is not None
            else None
        )

        base_cfg = latest_draft.config if latest_draft else OpsEventConfig(
            event_kind=request.event_kind,
            segment=request.segment,
            start_day=request.start_day,
            end_day=request.start_day + request.duration_days - 1,
            rewards=payload.rewards,
            reward_multiplier=payload.reward_multiplier,
        )
        sim_cfg = OpsEventConfig(
            event_kind=base_cfg.event_kind,
            segment=payload.segment or base_cfg.segment,
            start_day=payload.start_day if payload.start_day is not None else base_cfg.start_day,
            end_day=payload.end_day if payload.end_day is not None else base_cfg.end_day,
            rewards=payload.rewards,
            reward_multiplier=payload.reward_multiplier,
        )
        baseline_dau = ctx.baseline_dau if ctx else 100.0
        existing = ctx.existing_events if ctx else []
        violations = validate_ops_event_config(
            self.policy,
            sim_cfg,
            existing_events=existing,
            baseline_dau=baseline_dau,
            estimated_target_users=payload.estimated_target_users,
            per_user_value_cap_override=request.per_user_budget_cap,
            event_total_value_cap_override=request.event_total_budget_cap,
            free_text_fields=extract_draft_free_text_fields(latest_draft) if latest_draft else None,
        )
        table = compute_reward_table(
            self.policy,
            sim_cfg,
            baseline_dau=baseline_dau,
            estimated_target_users_override=payload.estimated_target_users,
        )
        return OpsSimulateResponse(
            passed=len(violations) == 0,
            violations=violations,
            reward_table=table,
        )

    def submit_decision(
        self, run_id: str, payload: OpsDecisionRequest
    ) -> OpsRunDetailResponse:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")

        target_map = {
            "approve": "approved",
            "reject": "rejected",
            "request_changes": "needs_human_edit",
        }
        try:
            assert_valid_transition(row.status, target_map[payload.action])
        except InvalidStatusTransitionError as exc:
            raise AiServiceError(409, "invalid_status_transition", str(exc)) from exc

        config = {"configurable": {"thread_id": run_id}}
        with self._open_graph() as graph:
            graph.invoke(
                Command(
                    resume={
                        "action": payload.action,
                        "actor_label": payload.actor_label,
                        "note": payload.note,
                    }
                ),
                config=config,
            )
        return self.get_run_detail(run_id)

    def apply_run(
        self, run_id: str, payload: OpsApplyRequest
    ) -> OpsRunDetailResponse:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")

        # Idempotent replay if already applied
        if row.status == "applied":
            return self.get_run_detail(run_id)

        try:
            assert_valid_transition(row.status, "applying")
        except InvalidStatusTransitionError as exc:
            raise AiServiceError(409, "approval_required", str(exc)) from exc

        config = {"configurable": {"thread_id": run_id}}
        with self._open_graph() as graph:
            graph.invoke(
                Command(
                    resume={
                        "action": "apply",
                        "actor_label": payload.actor_label,
                        "note": payload.note,
                    }
                ),
                config=config,
            )
        return self.get_run_detail(run_id)

    def export_document(
        self, run_id: str, *, doc: Literal["notice", "plan"], actor_label: str = "liveops-lead"
    ) -> tuple[str, str]:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")
        if row.status not in ("approved", "applying", "applied", "apply_failed"):
            raise AiServiceError(
                409,
                "approval_required",
                f"승인 전에는 문서를 내보낼 수 없습니다(현재 상태: {row.status}).",
            )
        if not row.documents_json:
            raise AiServiceError(404, "documents_missing", "생성된 문서가 없습니다.")

        docs = OpsRenderedDocuments.model_validate(json.loads(row.documents_json))
        self.db.add(
            OpsAuditLogRow(
                run_id=run_id,
                actor_label=actor_label,
                action="export",
                note=f"doc={doc}",
                created_at_utc=_utc_now(),
            )
        )
        self.db.commit()
        if doc == "notice":
            return f"{run_id}_user_notice.md", docs.user_notice_md
        return f"{run_id}_internal_plan.md", docs.internal_plan_md

    def list_runs(self, *, limit: int = 50) -> OpsRunListResponse:
        rows = self.db.scalars(
            select(OpsRunRow).order_by(desc(OpsRunRow.created_at_utc)).limit(limit)
        ).all()
        items: list[OpsRunSummaryItem] = []
        for r in rows:
            req = OpsRunCreateRequest.model_validate(json.loads(r.request_json))
            steps = self.db.scalars(
                select(OpsRunStepRow).where(OpsRunStepRow.run_id == r.run_id)
            ).all()
            ledger_ids = [s.ai_ledger_id for s in steps if s.ai_ledger_id is not None]
            total_krw = 0.0
            if ledger_ids:
                ledgers = self.db.scalars(
                    select(AiCallLedgerRow).where(AiCallLedgerRow.id.in_(ledger_ids))
                ).all()
                total_krw = round(
                    sum(
                        l.actual_krw if l.actual_krw is not None else l.reserved_krw
                        for l in ledgers
                    ),
                    2,
                )
            items.append(
                OpsRunSummaryItem(
                    run_id=r.run_id,
                    kind=r.kind,
                    status=r.status,  # type: ignore[arg-type]
                    source_type=r.source_type,
                    source_id=r.source_id,
                    snapshot_id=r.snapshot_id,
                    event_kind=req.event_kind,
                    segment=req.segment,
                    rewrite_count=r.rewrite_count,
                    total_ai_krw=total_krw,
                    created_at_utc=r.created_at_utc,
                    updated_at_utc=r.updated_at_utc,
                )
            )
        return OpsRunListResponse(runs=items)

    def get_run_detail(self, run_id: str) -> OpsRunDetailResponse:
        row = self.db.get(OpsRunRow, run_id)
        if row is None:
            raise AiServiceError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")

        req = OpsRunCreateRequest.model_validate(json.loads(row.request_json))
        ctx = (
            OpsRunContextSnapshot.model_validate(json.loads(row.context_json))
            if row.context_json
            else None
        )
        reward_table = (
            RewardComputation.model_validate(json.loads(row.reward_table_json))
            if row.reward_table_json
            else None
        )
        documents = (
            OpsRenderedDocuments.model_validate(json.loads(row.documents_json))
            if row.documents_json
            else None
        )
        apply_result = (
            OpsApplyResult.model_validate(json.loads(row.apply_result_json))
            if row.apply_result_json
            else None
        )

        step_rows = self.db.scalars(
            select(OpsRunStepRow)
            .where(OpsRunStepRow.run_id == run_id)
            .order_by(OpsRunStepRow.id.asc())
        ).all()
        ledger_ids = [s.ai_ledger_id for s in step_rows if s.ai_ledger_id is not None]
        ledgers_by_id: dict[int, AiCallLedgerRow] = {}
        if ledger_ids:
            for l in self.db.scalars(
                select(AiCallLedgerRow).where(AiCallLedgerRow.id.in_(ledger_ids))
            ).all():
                ledgers_by_id[l.id] = l

        steps: list[OpsRunStepItem] = []
        total_in = 0
        total_out = 0
        total_krw = 0.0
        total_ms = 0
        for s in step_rows:
            total_ms += s.duration_ms
            lr = ledgers_by_id.get(s.ai_ledger_id) if s.ai_ledger_id is not None else None
            eff_krw: float | None = None
            if lr is not None:
                eff_krw = round(
                    lr.actual_krw if lr.actual_krw is not None else lr.reserved_krw, 2
                )
                total_krw = round(total_krw + eff_krw, 2)
                total_in += lr.input_tokens or 0
                total_out += lr.output_tokens or 0
            steps.append(
                OpsRunStepItem(
                    id=s.id,
                    step=s.step,
                    status=s.status,
                    started_at_utc=s.started_at_utc,
                    ended_at_utc=s.ended_at_utc,
                    duration_ms=s.duration_ms,
                    ai_ledger_id=s.ai_ledger_id,
                    error_code=s.error_code,
                    input_tokens=lr.input_tokens if lr else None,
                    output_tokens=lr.output_tokens if lr else None,
                    estimated_krw=eff_krw,
                )
            )

        draft_rows = self.db.scalars(
            select(OpsDraftRow)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(OpsDraftRow.version.asc())
        ).all()
        drafts: list[OpsDraftVersionItem] = [
            OpsDraftVersionItem(
                id=d.id,
                version=d.version,
                author=d.author,  # type: ignore[arg-type]
                content=OpsDraftContent.model_validate(json.loads(d.content_json)),
                violations=[
                    PolicyViolation.model_validate(v)
                    for v in json.loads(d.violations_json or "[]")
                ],
                created_at_utc=d.created_at_utc,
            )
            for d in draft_rows
        ]
        latest_violations = drafts[-1].violations if drafts else []

        audit_rows = self.db.scalars(
            select(OpsAuditLogRow)
            .where(OpsAuditLogRow.run_id == run_id)
            .order_by(OpsAuditLogRow.id.asc())
        ).all()
        audit_log = [
            OpsAuditLogItem(
                id=a.id,
                actor_label=a.actor_label,
                action=a.action,
                note=a.note,
                created_at_utc=a.created_at_utc,
            )
            for a in audit_rows
        ]

        return OpsRunDetailResponse(
            run_id=row.run_id,
            kind=row.kind,
            status=row.status,  # type: ignore[arg-type]
            request=req,
            source_type=row.source_type,
            source_id=row.source_id,
            snapshot_id=row.snapshot_id,
            rewrite_count=row.rewrite_count,
            context=ctx,
            steps=steps,
            drafts=drafts,
            latest_violations=latest_violations,
            reward_table=reward_table,
            documents=documents,
            apply_result=apply_result,
            audit_log=audit_log,
            total_input_tokens=total_in,
            total_output_tokens=total_out,
            total_ai_krw=total_krw,
            total_duration_ms=total_ms,
            ai_status=self.ai_service.get_status(),
            created_at_utc=row.created_at_utc,
            updated_at_utc=row.updated_at_utc,
        )
