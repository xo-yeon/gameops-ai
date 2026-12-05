from __future__ import annotations

import json
from datetime import datetime, timezone
from pydantic import ValidationError
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.config import Settings, settings as default_settings
from app.db.models import AiFeatureCacheRow, ProposalDecisionRow
from app.domain.briefing import (
    calculate_cost_usd_krw,
    estimate_max_reservation_usd_krw,
)
from app.domain.proposals import (
    PROPOSAL_JSON_SCHEMA,
    PROPOSAL_PROMPT_VERSION,
    PROPOSAL_SYSTEM_PROMPT,
    ProposalVerificationError,
    assess_proposal_sufficiency,
    build_proposal_user_prompt,
    verify_event_proposals,
)
from app.repositories.ai_repository import (
    AiRepository,
    BriefingInProgressError,
    BudgetExceededError,
)
from app.schemas.proposals import (
    EventProposalContent,
    ProposalContextResponse,
    ProposalDecisionCreateRequest,
    ProposalDecisionRecord,
    ProposalMetadata,
)
from app.schemas.trends import TrendSnapshot
from app.services.ai_provider import (
    AnthropicBriefingProvider,
    BriefingProvider,
    ProviderCallError,
    ProviderTimeoutError,
)
from app.services.ai_service import AiBriefingService, AiServiceError
from app.services.datalab_client import DataLabClient
from app.services.trend_service import TrendService

FEATURE_EVENT_PROPOSAL = "event_proposal"


class ProposalService:
    def __init__(
        self,
        db: Session,
        *,
        cfg: Settings | None = None,
        provider: BriefingProvider | None = None,
        datalab_client: DataLabClient | None = None,
    ) -> None:
        self.db = db
        self.cfg = cfg or default_settings
        self.ai_repo = AiRepository(db)
        self.ai_service = AiBriefingService(db, cfg=self.cfg, provider=provider)
        self.trend_service = TrendService(
            db, cfg=self.cfg, provider=provider, datalab_client=datalab_client
        )
        self._provider = provider

    def list_decisions(self, snapshot_id: str) -> list[ProposalDecisionRecord]:
        stmt = (
            select(ProposalDecisionRow)
            .where(ProposalDecisionRow.snapshot_id == snapshot_id)
            .order_by(desc(ProposalDecisionRow.id))
        )
        rows = self.db.scalars(stmt).all()
        return [
            ProposalDecisionRecord(
                id=r.id,
                snapshot_id=r.snapshot_id,
                proposal_id=r.proposal_id,
                proposal_title=r.proposal_title,
                decision=r.decision,  # type: ignore[arg-type]
                reviewer_label=r.reviewer_label,
                note=r.note,
                created_at_utc=r.created_at_utc,
            )
            for r in rows
        ]

    def record_decision(
        self, payload: ProposalDecisionCreateRequest
    ) -> ProposalDecisionRecord:
        cache_stmt = select(AiFeatureCacheRow).where(
            AiFeatureCacheRow.feature_type == FEATURE_EVENT_PROPOSAL,
            AiFeatureCacheRow.target_id == payload.snapshot_id,
        )
        cache_rows = self.db.scalars(cache_stmt).all()
        valid_proposal_ids: set[str] = set()
        for cr in cache_rows:
            try:
                parsed = EventProposalContent.model_validate(json.loads(cr.content_json))
                for prop in parsed.proposals:
                    valid_proposal_ids.add(prop.proposal_id)
            except Exception:
                continue
        if payload.proposal_id not in valid_proposal_ids:
            raise AiServiceError(
                404,
                "proposal_not_found",
                f"스냅샷 '{payload.snapshot_id}'에 생성된 제안 '{payload.proposal_id}'을(를) 찾을 수 없습니다.",
            )

        row = ProposalDecisionRow(
            snapshot_id=payload.snapshot_id,
            proposal_id=payload.proposal_id,
            proposal_title=payload.proposal_title,
            decision=payload.decision,
            reviewer_label=payload.reviewer_label,
            note=payload.note,
            created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return ProposalDecisionRecord(
            id=row.id,
            snapshot_id=row.snapshot_id,
            proposal_id=row.proposal_id,
            proposal_title=row.proposal_title,
            decision=row.decision,  # type: ignore[arg-type]
            reviewer_label=row.reviewer_label,
            note=row.note,
            created_at_utc=row.created_at_utc,
        )

    def _to_response(
        self,
        snapshot: TrendSnapshot,
        cache_row: AiFeatureCacheRow | None,
        *,
        reused: bool,
    ) -> ProposalContextResponse:
        is_insuf, insuf_reason = assess_proposal_sufficiency(snapshot)
        decisions = self.list_decisions(snapshot.snapshot_id)
        if cache_row is None:
            return ProposalContextResponse(
                snapshot=snapshot,
                is_insufficient_for_proposals=is_insuf,
                insufficient_reason=insuf_reason,
                content=None,
                metadata=None,
                decisions=decisions,
                ai_status=self.ai_service.get_status(),
            )
        return ProposalContextResponse(
            snapshot=snapshot,
            is_insufficient_for_proposals=is_insuf,
            insufficient_reason=insuf_reason,
            content=EventProposalContent.model_validate_json(cache_row.content_json),
            metadata=ProposalMetadata(
                snapshot_id=cache_row.target_id,
                provider=cache_row.provider,
                model=cache_row.model,
                prompt_version=cache_row.prompt_version,
                input_tokens=cache_row.input_tokens,
                output_tokens=cache_row.output_tokens,
                estimated_usd=cache_row.estimated_usd,
                estimated_krw=cache_row.estimated_krw,
                usd_krw_rate=cache_row.usd_krw_rate,
                cached=reused,
                created_at_utc=cache_row.created_at_utc,
                is_estimate=True,
            ),
            decisions=decisions,
            ai_status=self.ai_service.get_status(),
        )

    def get_context(
        self, *, source_type: str, source_id: str, days: int = 14
    ) -> ProposalContextResponse:
        snapshot = self.trend_service.load_snapshot(
            source_type=source_type, source_id=source_id, days=days
        )
        cached = self.ai_repo.get_feature_cache(
            feature_type=FEATURE_EVENT_PROPOSAL,
            target_id=snapshot.snapshot_id,
            model=self.cfg.ai_model,
            prompt_version=PROPOSAL_PROMPT_VERSION,
        )
        return self._to_response(snapshot, cached, reused=True)

    def _resolve_provider(self) -> BriefingProvider:
        if self._provider is not None:
            return self._provider
        if (
            self.cfg.anthropic_api_key is None
            or not self.cfg.anthropic_api_key.get_secret_value().strip()
        ):
            raise AiServiceError(
                503, "ai_key_missing", "ANTHROPIC_API_KEY가 설정되어 있지 않습니다."
            )
        return AnthropicBriefingProvider(
            api_key=self.cfg.anthropic_api_key.get_secret_value().strip(),
            timeout_seconds=self.cfg.ai_timeout_seconds,
        )

    def generate_proposals(
        self, *, source_type: str, source_id: str, days: int = 14
    ) -> ProposalContextResponse:
        snapshot = self.trend_service.load_snapshot(
            source_type=source_type, source_id=source_id, days=days
        )

        # Guard: if insufficient data or no past liveops events, refuse before calling AI
        is_insuf, insuf_reason = assess_proposal_sufficiency(snapshot)
        if is_insuf:
            raise AiServiceError(
                400,
                "insufficient_data",
                insuf_reason or "과거 이벤트 기록 또는 관측 일수가 부족해 제안을 생성할 수 없습니다.",
            )

        cached = self.ai_repo.get_feature_cache(
            feature_type=FEATURE_EVENT_PROPOSAL,
            target_id=snapshot.snapshot_id,
            model=self.cfg.ai_model,
            prompt_version=PROPOSAL_PROMPT_VERSION,
        )
        if cached is not None:
            return self._to_response(snapshot, cached, reused=True)

        if not self.cfg.ai_enabled:
            raise AiServiceError(
                503,
                "ai_disabled",
                "AI 이벤트 제안이 비활성화되어 있습니다(GAMEOPS_AI_ENABLED=false).",
            )
        if not self.ai_service.get_status().key_configured:
            raise AiServiceError(
                503, "ai_key_missing", "ANTHROPIC_API_KEY가 설정되어 있지 않습니다."
            )

        provider = self._resolve_provider()
        user_prompt = build_proposal_user_prompt(snapshot)
        reserved_usd, reserved_krw = estimate_max_reservation_usd_krw(
            PROPOSAL_SYSTEM_PROMPT,
            user_prompt,
            max_tokens=self.cfg.ai_max_tokens,
            input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
            output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
            usd_krw_rate=self.cfg.usd_krw_rate,
        )

        try:
            ledger = self.ai_repo.reserve_feature_call(
                feature_type=FEATURE_EVENT_PROPOSAL,
                target_id=snapshot.snapshot_id,
                provider=provider.provider_name,
                model=self.cfg.ai_model,
                prompt_version=PROPOSAL_PROMPT_VERSION,
                reserved_usd=reserved_usd,
                reserved_krw=reserved_krw,
                usd_krw_rate=self.cfg.usd_krw_rate,
                monthly_cap_krw=self.cfg.ai_monthly_cap_krw,
            )
        except BudgetExceededError as exc:
            raise AiServiceError(429, "budget_exceeded", str(exc)) from exc
        except BriefingInProgressError as exc:
            raise AiServiceError(
                409,
                "briefing_in_progress",
                "동일한 이벤트 제안 생성 요청이 진행 중입니다. 잠시 후 다시 조회하세요.",
            ) from exc
        if isinstance(ledger, AiFeatureCacheRow):
            return self._to_response(snapshot, ledger, reused=True)

        try:
            result = provider.generate_briefing(
                model=self.cfg.ai_model,
                system_prompt=PROPOSAL_SYSTEM_PROMPT,
                user_prompt=user_prompt,
                json_schema=PROPOSAL_JSON_SCHEMA,
                max_tokens=self.cfg.ai_max_tokens,
                effort="low",
            )
        except ProviderTimeoutError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="timeout", error_code="provider_timeout"
            )
            raise AiServiceError(
                504,
                "provider_timeout",
                "AI 이벤트 제안 요청이 시간 초과되었습니다(안전상 예약액 유지).",
            ) from exc
        except ProviderCallError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="provider_error"
            )
            raise AiServiceError(
                502, "provider_error", "AI 모델 호출 중 오류가 발생했습니다."
            ) from exc
        except Exception as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id, status="failed", error_code="unexpected_error"
            )
            raise AiServiceError(
                502, "unexpected_error", "AI 이벤트 제안 중 예기치 않은 오류가 발생했습니다."
            ) from exc

        actual_usd: float | None = None
        actual_krw: float | None = None
        if result.input_tokens is not None and result.output_tokens is not None:
            actual_usd, actual_krw = calculate_cost_usd_krw(
                result.input_tokens,
                result.output_tokens,
                input_usd_per_mtok=self.cfg.ai_input_usd_per_mtok,
                output_usd_per_mtok=self.cfg.ai_output_usd_per_mtok,
                usd_krw_rate=self.cfg.usd_krw_rate,
            )

        if result.stop_reason in ("refusal", "max_tokens"):
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status=result.stop_reason,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code=f"stop_reason_{result.stop_reason}",
            )
            raise AiServiceError(
                422,
                f"stop_reason_{result.stop_reason}",
                f"모델 응답이 중단되었습니다(stop_reason={result.stop_reason}).",
            )

        try:
            content = EventProposalContent.model_validate(json.loads(result.raw_text))
        except (json.JSONDecodeError, ValidationError) as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status="failed",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code="invalid_json_schema",
            )
            raise AiServiceError(
                422,
                "invalid_json_schema",
                "모델 응답이 지정된 이벤트 제안 스키마와 일치하지 않습니다.",
            ) from exc

        try:
            verify_event_proposals(snapshot, content)
        except ProposalVerificationError as exc:
            self.ai_repo.finalize_ledger_call(
                ledger.id,
                status="citation_failed",
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                actual_usd=actual_usd,
                actual_krw=actual_krw,
                error_code="proposal_verification_failed",
            )
            raise AiServiceError(
                422,
                "proposal_verification_failed",
                f"이벤트 제안 검증에 실패해 표시하지 않습니다: {exc}",
            ) from exc

        saved = self.ai_repo.complete_feature_call(
            ledger=ledger,
            content_json=content.model_dump_json(),
            input_tokens=result.input_tokens,
            output_tokens=result.output_tokens,
            actual_usd=actual_usd,
            actual_krw=actual_krw,
        )
        return self._to_response(snapshot, saved, reused=False)
