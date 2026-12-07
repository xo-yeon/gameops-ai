"""Tests for Subtask 1-2: LangGraph event plan workflow, interrupt/resume, rewrite, and budget safety."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import anthropic
import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.db.base import Base
from app.db.models import AiCallLedgerRow, MockOpsAppliedRow
from app.domain.ops_docs import DOCS_JSON_SCHEMA, DRAFT_JSON_SCHEMA
from app.domain.ops_policy import OpsEventConfig, RewardGrantItem
from app.schemas.ops_runs import (
    OpsApplyRequest,
    OpsDecisionRequest,
    OpsDraftContent,
    OpsDraftPlanFields,
    OpsDraftSaveRequest,
    OpsRunCreateRequest,
)
from app.services.ai_provider import ProviderCallResult
from app.services.ai_service import AiServiceError
from app.services.mock_ops_service import reset_mock_ops_failure_counters
from app.services.ops_run_service import OpsRunService


class SequenceFakeProvider:
    provider_name = "anthropic"

    def __init__(self, handlers: list[Callable[[str, str], ProviderCallResult]]) -> None:
        self._handlers = list(handlers)
        self.calls: list[dict[str, str]] = []

    def generate_briefing(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict,
        max_tokens: int,
        effort: str,
    ) -> ProviderCallResult:
        self.calls.append({"model": model, "system_prompt": system_prompt, "user_prompt": user_prompt})
        if not self._handlers:
            raise AssertionError("Unexpected extra AI provider call")
        handler = self._handlers.pop(0)
        return handler(system_prompt, user_prompt)


def _valid_draft_json(*, gem_qty: int = 150, stamina_qty: int = 5, segment: str = "all", extra_rewards: list[dict] | None = None, background: str | None = None) -> str:
    rewards = [
        {"item_id": "ITM-GEM", "qty_per_user": gem_qty},
        {"item_id": "ITM-STAMINA-50", "qty_per_user": stamina_qty},
    ]
    if extra_rewards:
        rewards.extend(extra_rewards)
    return json.dumps(
        {
            "plan": {
                "background": background
                or "최근 {dau_latest} 및 직전 평균({dau_avg_7d}) 흐름과 Chapter-3 구간 데이터를 바탕으로 {period} 이벤트를 제안합니다.",
                "target_metric_id": "dau",
                "target_description": "{segment_label} 모험가를 대상으로 합니다.",
                "participation_condition": "기간 중 접속하여 일일 출석 및 Stage-3 도전을 완료하면 보상을 수령합니다.",
                "risks": ["보상 수량과 일정은 운영 담당자의 최종 확정이 필요합니다."],
                "success_check_plan": "진행 기간의 {dau_latest}와 {dau_avg_7d} 추이를 비교하며 인과로 단정하지 않습니다.",
                "prelaunch_checklist": [
                    "보상 한도 및 대상 구간 레벨 제한 검토",
                    "동일 유형 일정 중복 여부 확인",
                ],
            },
            "config": {
                "event_kind": "login_bonus",
                "segment": segment,
                "start_day": 20,
                "end_day": 26,
                "rewards": rewards,
                "reward_multiplier": 1.0,
            },
        },
        ensure_ascii=False,
    )


def _valid_docs_json(*, notice_body: str | None = None, plan_summary: str | None = None) -> str:
    return json.dumps(
        {
            "internal_plan_summary": plan_summary
            or "{period} 동안 {segment_label} 대상으로 {event_kind_label}을 진행합니다.",
            "internal_plan_body": "최근 지표 {dau_latest}와 직전 평균 {dau_avg_7d}, 예상 대상자 {estimated_target_users} 기준으로 {reward_table} 보상을 구성했습니다.",
            "user_notice_title": "{event_kind_label} 진행 안내",
            "user_notice_body": notice_body
            or "{period} 동안 {segment_label} 모험가님께 {reward_list} 보상을 드립니다. SSR 및 Chapter-3 안내를 확인하세요.",
            "user_notice_cautions": [
                "보상은 우편함으로 지급되며 기간 내 수령이 필요합니다.",
            ],
        },
        ensure_ascii=False,
    )


def _make_env(tmp_path: Path, *, ai_enabled: bool = True, monthly_cap_krw: float = 10000.0, fail_first_n: int = 0):
    reset_mock_ops_failure_counters()
    tmp_path.mkdir(parents=True, exist_ok=True)
    db_path = tmp_path / "ops_test.sqlite"
    graph_path = tmp_path / "graph_cp.sqlite"
    engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url=f"sqlite:///{db_path}",
        graph_checkpoint_path=str(graph_path),
        ai_enabled=ai_enabled,
        ai_monthly_cap_krw=monthly_cap_krw,
        anthropic_api_key=None,
        mockops_fail_first_n=fail_first_n,
    )
    return SessionLocal, cfg


def _base_request(**overrides) -> OpsRunCreateRequest:
    data = {
        "event_kind": "login_bonus",
        "goal_memo": "접속 감소 회복을 위한 출석 보너스 기획",
        "segment": "all",
        "start_day": 20,
        "duration_days": 7,
        "source_type": "synthetic",
        "source_id": "eval_activity_drop",
        "window_days": 14,
    }
    data.update(overrides)
    return OpsRunCreateRequest(**data)


def test_stage1_ai_json_schemas_match_anthropic_transform_schema() -> None:
    for schema in (DRAFT_JSON_SCHEMA, DOCS_JSON_SCHEMA):
        assert anthropic.transform_schema(schema) == schema


def test_normal_flow_restart_recovery_and_apply(tmp_path: Path) -> None:
    SessionLocal, cfg = _make_env(tmp_path)
    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1200, 400),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 1000, 350),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request())
        assert detail.status == "awaiting_approval"
        assert detail.rewrite_count == 0
        assert len(detail.drafts) == 1
        assert detail.latest_violations == []
        assert detail.reward_table is not None
        assert detail.documents is not None
        assert detail.documents.author == "ai"
        assert "Day 20~Day 26" in detail.documents.user_notice_md
        assert "확정 필요" in detail.documents.internal_plan_md
        run_id = detail.run_id

        # Approval-gated actions blocked with 409 before approval
        with pytest.raises(AiServiceError) as exc_apply:
            svc.apply_run(run_id, OpsApplyRequest(actor_label="ops"))
        assert exc_apply.value.status_code == 409

        with pytest.raises(AiServiceError) as exc_exp:
            svc.export_document(run_id, doc="notice")
        assert exc_exp.value.status_code == 409

    # Simulate server restart: brand-new Session & OpsRunService opening same SqliteSaver checkpoint file
    with SessionLocal() as db2:
        svc2 = OpsRunService(db2, cfg=cfg, provider=SequenceFakeProvider([]))
        approved = svc2.submit_decision(
            run_id,
            OpsDecisionRequest(action="approve", actor_label="lead-ops", note="승인 완료"),
        )
        assert approved.status == "approved"

        # Export now succeeds
        fname, notice_md = svc2.export_document(run_id, doc="notice", actor_label="lead-ops")
        assert fname.endswith("_user_notice.md")
        assert "보석" in notice_md

        # Apply succeeds & writes 1 row to mock_ops_applied
        applied = svc2.apply_run(run_id, OpsApplyRequest(actor_label="lead-ops", note="반영"))
        assert applied.status == "applied"
        assert applied.apply_result is not None
        assert applied.apply_result.attempts == 1
        assert applied.apply_result.idempotency_key == f"ops-run-{run_id}"

        # Idempotent second apply still leaves 1 row
        applied2 = svc2.apply_run(run_id, OpsApplyRequest(actor_label="lead-ops"))
        assert applied2.status == "applied"
        assert len(db2.scalars(select(MockOpsAppliedRow)).all()) == 1
        assert len(db2.scalars(select(AiCallLedgerRow)).all()) == 2


def test_block_and_single_rewrite_passes(tmp_path: Path) -> None:
    SessionLocal, cfg = _make_env(tmp_path)
    # 1st draft exceeds per_user_value_cap (300*1 + 10*10 + 1*300 = 700 > 600)
    bad_first = _valid_draft_json(
        gem_qty=300,
        stamina_qty=10,
        segment="level_30_plus",
        extra_rewards=[{"item_id": "ITM-SSR-TICKET", "qty_per_user": 1}],
    )
    # 2nd draft (rewrite) lowers gem_qty to 200 -> 200 + 100 + 300 = 600 <= 600
    good_second = _valid_draft_json(
        gem_qty=200,
        stamina_qty=10,
        segment="level_30_plus",
        extra_rewards=[{"item_id": "ITM-SSR-TICKET", "qty_per_user": 1}],
    )
    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", bad_first, 1100, 380),
            lambda _s, _u: ProviderCallResult("end_turn", good_second, 1300, 410),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 950, 320),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request(segment="level_30_plus"))
        assert detail.status == "awaiting_approval"
        assert detail.rewrite_count == 1
        assert len(detail.drafts) == 2
        assert any(v.code == "per_user_value_exceeded" for v in detail.drafts[0].violations)
        assert detail.drafts[1].violations == []
        # Rewrite prompt included violation details
        assert "per_user_value_exceeded" in provider.calls[1]["user_prompt"]


def test_rewrite_failure_goes_to_needs_human_edit_and_recovers(tmp_path: Path) -> None:
    SessionLocal, cfg = _make_env(tmp_path)
    bad_draft = _valid_draft_json(gem_qty=300, stamina_qty=10, segment="level_30_plus", extra_rewards=[{"item_id": "ITM-SSR-TICKET", "qty_per_user": 1}])
    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", bad_draft, 1000, 300),
            lambda _s, _u: ProviderCallResult("end_turn", bad_draft, 1100, 300),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 900, 300),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request(segment="level_30_plus"))
        assert detail.status == "needs_human_edit"
        assert detail.rewrite_count == 1
        assert len(detail.latest_violations) >= 1

        # Human edits draft to comply with cap
        fixed_content = OpsDraftContent(
            plan=OpsDraftPlanFields(
                background="운영자가 {period} 이벤트를 직접 조정했습니다.",
                target_metric_id="dau",
                target_description="{segment_label} 대상",
                participation_condition="출석 참여 시 보상 지급",
                risks=["수동 조정 후 모니터링 필요"],
                success_check_plan="{dau_latest} 추이 확인",
                prelaunch_checklist=["최종 확인"],
            ),
            config=OpsEventConfig(
                event_kind="login_bonus",
                segment="level_30_plus",
                start_day=20,
                end_day=26,
                rewards=[RewardGrantItem(item_id="ITM-GEM", qty_per_user=200)],
                reward_multiplier=1.0,
            ),
        )
        updated = svc.save_human_draft(
            detail.run_id,
            OpsDraftSaveRequest(actor_label="ops-editor", note="보상 하향", content=fixed_content),
        )
        assert updated.status == "awaiting_approval"
        assert len(updated.drafts) == 3
        assert updated.drafts[-1].author == "human"
        assert updated.latest_violations == []


def test_ai_disabled_and_budget_exceeded_route_to_needs_human_edit_zero_calls(tmp_path: Path) -> None:
    # 1. AI disabled
    SessionLocal, cfg = _make_env(tmp_path / "disabled", ai_enabled=False)
    provider = SequenceFakeProvider([])
    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request())
        assert detail.status == "needs_human_edit"
        assert len(provider.calls) == 0
        assert any(s.step == "draft" and s.error_code == "ai_disabled" for s in detail.steps)

        # Invalid status transition: approving while in needs_human_edit must raise 409
        with pytest.raises(AiServiceError) as exc_trans:
            svc.submit_decision(
                detail.run_id, OpsDecisionRequest(action="approve", actor_label="ops")
            )
        assert exc_trans.value.status_code == 409

    # 2. Budget exceeded (cap=5 KRW < reservation)
    SessionLocal2, cfg2 = _make_env(tmp_path / "budget", ai_enabled=True, monthly_cap_krw=5.0)
    provider2 = SequenceFakeProvider([])
    with SessionLocal2() as db:
        svc = OpsRunService(db, cfg=cfg2, provider=provider2)
        detail = svc.create_run(_base_request())
        assert detail.status == "needs_human_edit"
        assert len(provider2.calls) == 0
        assert any(s.step == "draft" and s.error_code == "budget_exceeded" for s in detail.steps)


def test_notice_internal_placeholder_and_free_text_digits_fallback_to_code_template(
    tmp_path: Path,
) -> None:
    # 1. Internal placeholder in AI user notice -> fallback to code_template, awaiting_approval, draft violations untouched
    SessionLocal, cfg = _make_env(tmp_path / "internal_ph")
    bad_notice_docs = _valid_docs_json(
        notice_body="최근 {dau_latest} 감소로 {period} 이벤트를 진행합니다."
    )
    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1000, 300),
            lambda _s, _u: ProviderCallResult("end_turn", bad_notice_docs, 1000, 300),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request())
        assert detail.status == "awaiting_approval"
        assert detail.documents is not None
        assert detail.documents.author == "code_template"
        assert "{dau_latest}" not in detail.documents.user_notice_md
        assert "이벤트을" not in detail.documents.user_notice_md
        assert "안내입니다." in detail.documents.user_notice_md
        assert detail.latest_violations == []
        assert len(provider.calls) == 2
        doc_steps = [s for s in detail.steps if s.step == "render_docs"]
        assert len(doc_steps) == 1
        assert doc_steps[0].status == "fallback"
        assert doc_steps[0].error_code == "internal_placeholder_in_notice"
        assert doc_steps[0].ai_ledger_id is not None

    # 2. Raw digits in AI user notice (e.g. "1인당 보석 300개") -> fallback to code_template, 0 extra calls
    SessionLocal2, cfg2 = _make_env(tmp_path / "digits_in_notice")
    digit_notice_docs = _valid_docs_json(
        notice_body="이벤트 기간에 1인당 보석 300개를 지급합니다."
    )
    provider2 = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1000, 300),
            lambda _s, _u: ProviderCallResult("end_turn", digit_notice_docs, 1000, 300),
        ]
    )
    with SessionLocal2() as db2:
        svc2 = OpsRunService(db2, cfg=cfg2, provider=provider2)
        detail2 = svc2.create_run(_base_request())
        assert detail2.status == "awaiting_approval"
        assert detail2.documents is not None
        assert detail2.documents.author == "code_template"
        assert detail2.latest_violations == []
        assert len(provider2.calls) == 2
        doc_steps2 = [s for s in detail2.steps if s.step == "render_docs"]
        assert len(doc_steps2) == 1
        assert doc_steps2[0].status == "fallback"
        assert doc_steps2[0].error_code == "numeric_in_free_text"
        assert doc_steps2[0].ai_ledger_id is not None
