"""Tests for Subtask 1-9: notice-exposed draft checks, Korean particle correction, metric ID check, and real-output regression."""

from __future__ import annotations

import json
from pathlib import Path

from app.domain.ops_docs import (
    _substitute_placeholders,
    adjust_korean_particle,
    render_ops_documents,
    validate_draft_plan_rules,
)
from app.domain.ops_policy import RewardComputation
from app.schemas.ops_runs import (
    OpsDocumentsTemplates,
    OpsDraftContent,
    OpsRunContextSnapshot,
)
from app.services.ai_provider import ProviderCallResult
from app.services.ops_run_service import OpsRunService
from tests.test_ops_graph import (
    SequenceFakeProvider,
    _base_request,
    _make_env,
    _valid_docs_json,
    _valid_draft_json,
)

FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "stage1_real_outputs_2026-12-07.json"
)


def test_korean_particle_correction_all_cases() -> None:
    mapping = {
        "event_kind_label": "출석 보너스 이벤트",
        "segment_label": "복귀 유저 (14일 미접속 후 복귀)",
        "dau_latest": "66명 (코드 계산)",
        "dau_avg_7d": "115.71명 (코드 계산)",
        "reward_list": "보석 100개, 행동력 50 5개, 골드 주머니 5개",
        "period": "Day 20~Day 26 (7일간, 확정 필요)",
        "per_user_value": "175 gem_equivalent",
        "stage_failure_rate": "58% (코드 계산)",
        "estimated_target_users": "18명 (합성 정책 비율 · 확정 필요)",
    }

    assert _substitute_placeholders("{event_kind_label}을 진행", mapping) == "출석 보너스 이벤트를 진행"
    assert _substitute_placeholders("{event_kind_label}이 진행", mapping) == "출석 보너스 이벤트가 진행"
    assert (
        _substitute_placeholders("{segment_label}을 대상으로", mapping)
        == "복귀 유저 (14일 미접속 후 복귀)를 대상으로"
    )
    assert (
        _substitute_placeholders("{dau_latest}를 회복", mapping)
        == "66명 (코드 계산)을 회복"
    )
    assert (
        _substitute_placeholders("{reward_list}을 확인", mapping)
        == "보석 100개, 행동력 50 5개, 골드 주머니 5개를 확인"
    )
    assert (
        _substitute_placeholders("{dau_avg_7d}와 비교", mapping)
        == "115.71명 (코드 계산)과 비교"
    )
    assert (
        _substitute_placeholders("{dau_avg_7d}로 차이", mapping)
        == "115.71명 (코드 계산)으로 차이"
    )
    assert (
        _substitute_placeholders("{period}가 기존", mapping)
        == "Day 20~Day 26 (7일간, 확정 필요)이 기존"
    )
    # English / symbol endings stay unchanged
    assert (
        _substitute_placeholders("{per_user_value}가 한도", mapping)
        == "175 gem_equivalent가 한도"
    )
    assert (
        _substitute_placeholders("{stage_failure_rate}가 높아", mapping)
        == "58% (코드 계산)가 높아"
    )
    # Non-target suffixes ('이며', '입니다', '이다') MUST NOT be altered
    assert (
        _substitute_placeholders("{period}이며 {estimated_target_users}입니다.", mapping)
        == "Day 20~Day 26 (7일간, 확정 필요)이며 18명 (합성 정책 비율 · 확정 필요)입니다."
    )
    # Digit ㄹ rule: 1(일), 7(칠), 8(팔) use '로'; 3(삼), 6(육), 0(영) use '으로'
    assert adjust_korean_particle("Stage-1", "으로") == "로"
    assert adjust_korean_particle("Stage-7", "으로") == "로"
    assert adjust_korean_particle("Stage-8", "으로") == "로"
    assert adjust_korean_particle("Stage-3", "로") == "으로"
    assert adjust_korean_particle("Stage-6", "로") == "으로"
    assert adjust_korean_particle("Stage-2", "으로") == "로"


def test_participation_condition_internal_placeholder_triggers_rewrite_and_passes(
    tmp_path: Path,
) -> None:
    SessionLocal, cfg = _make_env(tmp_path)
    bad_draft = json.loads(_valid_draft_json())
    bad_draft["plan"]["participation_condition"] = (
        "{segment_label}이 접속하면 유저별 {per_user_value} 보상을 받습니다."
    )
    bad_draft["plan"]["target_metric_id"] = "dau_latest"

    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult(
                "end_turn", json.dumps(bad_draft, ensure_ascii=False), 1100, 350
            ),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1200, 360),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 950, 300),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(_base_request())
        assert detail.status == "awaiting_approval"
        assert detail.rewrite_count == 1
        v1_codes = {v.code for v in detail.drafts[0].violations}
        assert "internal_placeholder_in_notice_field" in v1_codes
        assert "unknown_metric_id" in v1_codes
        assert detail.drafts[1].violations == []
        assert detail.documents is not None
        assert "{" not in detail.documents.user_notice_md
        assert "}" not in detail.documents.user_notice_md


def test_notice_renderer_safety_net_never_leaves_braces() -> None:
    raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    draft = OpsDraftContent.model_validate(raw["outputs"]["event_plan_draft"])
    templates = OpsDocumentsTemplates.model_validate(raw["outputs"]["event_plan_docs"])
    context = OpsRunContextSnapshot.model_validate(raw["context"])
    reward_table = RewardComputation.model_validate(raw["reward_table"])

    # Even when raw unvalidated draft with {per_user_value}/{event_total_value} is rendered directly,
    # safety net guarantees zero '{' or '}' in user_notice_md.
    rendered = render_ops_documents(
        author="ai",
        templates=templates,
        draft=draft,
        reward_table=reward_table,
        context=context,
    )
    assert "{" not in rendered.user_notice_md
    assert "}" not in rendered.user_notice_md
    assert "{per_user_value}" not in rendered.user_notice_md
    assert "{event_total_value}" not in rendered.user_notice_md


def test_real_claude_output_fixture_2026_12_07_regression(tmp_path: Path) -> None:
    """Replay saved real Claude output from 2026-12-07 2nd verification with 0 real AI cost."""
    raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    real_draft = OpsDraftContent.model_validate(raw["outputs"]["event_plan_draft"])
    real_docs = OpsDocumentsTemplates.model_validate(raw["outputs"]["event_plan_docs"])
    context = OpsRunContextSnapshot.model_validate(raw["context"])
    reward_table = RewardComputation.model_validate(raw["reward_table"])

    # 1. Draft plan validation catches BOTH internal_placeholder_in_notice_field AND unknown_metric_id
    violations = validate_draft_plan_rules(
        real_draft, available_metric_ids=context.available_metric_ids
    )
    codes = {v.code for v in violations}
    assert "internal_placeholder_in_notice_field" in codes
    assert "unknown_metric_id" in codes

    # 2. End-to-end replay through OpsRunService (real draft -> caught -> clean rewrite -> real docs)
    clean_draft = json.loads(json.dumps(raw["outputs"]["event_plan_draft"], ensure_ascii=False))
    clean_draft["plan"]["target_metric_id"] = "dau"
    clean_draft["plan"]["participation_condition"] = (
        "{segment_label}에 해당하는 유저가 {period} 동안 접속하면 {reward_list} 보상을 유저별로 단회 수령합니다."
    )

    SessionLocal, cfg = _make_env(tmp_path)
    provider = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult(
                "end_turn",
                json.dumps(raw["outputs"]["event_plan_draft"], ensure_ascii=False),
                1200,
                400,
            ),
            lambda _s, _u: ProviderCallResult(
                "end_turn",
                json.dumps(clean_draft, ensure_ascii=False),
                1300,
                410,
            ),
            lambda _s, _u: ProviderCallResult(
                "end_turn",
                json.dumps(raw["outputs"]["event_plan_docs"], ensure_ascii=False),
                1100,
                380,
            ),
        ]
    )

    with SessionLocal() as db:
        svc = OpsRunService(db, cfg=cfg, provider=provider)
        detail = svc.create_run(
            _base_request(
                event_kind="login_bonus",
                segment="returning_14d",
                start_day=20,
                duration_days=7,
            )
        )
        assert detail.status == "awaiting_approval"
        assert detail.rewrite_count == 1
        assert any(
            v.code == "internal_placeholder_in_notice_field"
            for v in detail.drafts[0].violations
        )
        assert any(v.code == "unknown_metric_id" for v in detail.drafts[0].violations)
        assert detail.drafts[1].violations == []
        assert detail.documents is not None
        assert detail.documents.author == "ai"

        notice = detail.documents.user_notice_md
        plan_md = detail.documents.internal_plan_md

        # Zero unresolved braces anywhere in notice or plan
        assert "{" not in notice and "}" not in notice
        assert "{" not in plan_md and "}" not in plan_md

        # Verify all previously reported particle errors are eliminated
        for bad in (
            "복귀 유저 (14일 미접속 후 복귀)을",
            "출석 보너스 이벤트이",
            "출석 보너스 이벤트을",
            "66명 (코드 계산)를",
            "115.71명 (코드 계산)와",
            "115.71명 (코드 계산)로",
            "5개을",
            "5개이",
        ):
            assert bad not in notice, f"Unexpected particle error in notice: {bad}"
            assert bad not in plan_md, f"Unexpected particle error in plan: {bad}"

        # Verify corrected Korean particles & preserved non-target suffixes
        assert "복귀 유저 (14일 미접속 후 복귀)를 대상으로" in notice
        assert "출석 보너스 이벤트가 진행됩니다." in notice
        assert "골드 주머니 5개를 확인해 주세요." in notice
        assert "Day 20~Day 26 (7일간, 확정 필요)이며" in notice
        assert "66명 (코드 계산)을 최근 평균" in plan_md
        assert "115.71명 (코드 계산)과 비교합니다." in plan_md
        assert "출석 보너스 이벤트를 운영합니다." in plan_md

    # Direct render check against fixture reward_table & real_docs too
    direct = render_ops_documents(
        author="ai",
        templates=real_docs,
        draft=OpsDraftContent.model_validate(clean_draft),
        reward_table=reward_table,
        context=context,
    )
    assert "{" not in direct.user_notice_md
    assert "복귀 유저 (14일 미접속 후 복귀)를 대상으로 출석 보너스 이벤트가 진행됩니다." in direct.user_notice_md
