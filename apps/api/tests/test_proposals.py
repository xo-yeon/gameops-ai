import json
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.core.config import Settings
from app.db.base import Base, get_db
from app.db.models import AiCallLedgerRow
from app.main import create_app
from app.services.ai_provider import ProviderCallResult


class FakeProposalProvider:
    provider_name = "fake-anthropic"

    def __init__(self, handler) -> None:
        self._handler = handler
        self.calls: list[dict] = []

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
        self.calls.append({"model": model, "user_prompt": user_prompt})
        return self._handler(model, user_prompt)


def _setup_client(*, ai_enabled: bool = True, provider=None):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)
    app = create_app()
    cfg = Settings(ai_enabled=ai_enabled, ai_monthly_cap_krw=5000.0, anthropic_api_key=None)

    def override_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_settings] = lambda: cfg
    app.dependency_overrides[get_briefing_provider] = lambda: provider
    return TestClient(app), TestingSessionLocal


def _valid_proposals_payload() -> str:
    return json.dumps(
        {
            "summary": "최근 DAU 하락과 Chapter-3 스테이지 실패율 상승 구간을 겨냥한 운영 검토용 이벤트 초안입니다.",
            "insufficient_data": False,
            "proposals": [
                {
                    "proposal_id": "PROP-1",
                    "event_type": "stage_support",
                    "title": "Chapter-3 도전 지원 버프 이벤트",
                    "target_segment": "Chapter-3 정체 유저",
                    "duration_days": 5,
                    "target_metric_id": "stage_failure_rate",
                    "evidence_metric_ids": ["stage_failure_rate", "dau"],
                    "evidence_event_ids": ["LOP-002"],
                    "rationale": "v1.3.0 이후 스테이지 실패율 상승이 관측되었으며, 과거 LOP-002(Chapter-3 클리어 응원 주간) 운영 형식을 참고했습니다.",
                    "risks": ["과도한 버프 적용 시 밸런스 체감 저하 가능"],
                    "verification_plan": "이벤트 기간과 직전 동일 요일의 Chapter-3 실패율과 시도 횟수를 함께 모니터링합니다.",
                },
                {
                    "proposal_id": "PROP-2",
                    "event_type": "login_bonus",
                    "title": "주말 복귀 출석 지원",
                    "target_segment": "최근 단기 미접속 유저",
                    "duration_days": 3,
                    "target_metric_id": "dau",
                    "evidence_metric_ids": ["dau"],
                    "evidence_event_ids": ["LOP-001"],
                    "rationale": "최근 DAU 감소가 관측되어 주말 출석형 이벤트를 검토합니다(과거 LOP-001 일정 참고).",
                    "risks": ["재화 공급 일시 증가 가능성"],
                    "verification_plan": "기간 중 일별 DAU와 재화 공급·소비 비율을 함께 확인합니다.",
                },
            ],
            "limitations": [
                "예상 효과 수치를 추정하지 않았으며 과거 이벤트 전후 비교는 인과 증명이 아닙니다.",
                "게임에 자동 반영되지 않으며 운영자 검토 후 결정해야 합니다.",
            ],
        },
        ensure_ascii=False,
    )


def test_proposals_insufficient_data_blocks_call_and_reports_insufficient() -> None:
    provider = FakeProposalProvider(
        lambda *_: (_ for _ in ()).throw(AssertionError("Must not call AI on insufficient data"))
    )
    client, _ = _setup_client(ai_enabled=True, provider=provider)

    ctx = client.get(
        "/api/v1/proposals/context?source_type=synthetic&source_id=eval_insufficient&days=14"
    ).json()
    assert ctx["is_insufficient_for_proposals"] is True
    assert "부족" in (ctx["insufficient_reason"] or "")

    gen = client.post(
        "/api/v1/proposals/generate",
        json={"source_type": "synthetic", "source_id": "eval_insufficient", "days": 14},
    )
    assert gen.status_code == 400
    assert gen.json()["detail"]["code"] == "insufficient_data"
    assert len(provider.calls) == 0


def test_proposals_generate_cache_decisions_and_shared_ledger() -> None:
    provider = FakeProposalProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=_valid_proposals_payload(),
            input_tokens=1400,
            output_tokens=650,
        )
    )
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)

    r1 = client.post(
        "/api/v1/proposals/generate",
        json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
    )
    assert r1.status_code == 200
    body = r1.json()
    assert body["metadata"]["cached"] is False
    assert len(body["content"]["proposals"]) == 2
    assert len(provider.calls) == 1

    # Cache hit on second POST
    r2 = client.post(
        "/api/v1/proposals/generate",
        json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
    )
    assert r2.status_code == 200
    assert r2.json()["metadata"]["cached"] is True
    assert len(provider.calls) == 1

    # Shared ledger check
    with SessionLocal() as db:
        rows = db.scalars(select(AiCallLedgerRow)).all()
        assert len(rows) == 1
        assert rows[0].feature_type == "event_proposal"
        assert rows[0].status == "succeeded"

    # Record adopt/defer/reject decisions for generated proposals
    snap_id = body["snapshot"]["snapshot_id"]
    for idx, (pid, dec) in enumerate(
        [("PROP-1", "adopted"), ("PROP-2", "deferred"), ("PROP-1", "rejected")]
    ):
        res = client.post(
            "/api/v1/proposals/decisions",
            json={
                "snapshot_id": snap_id,
                "proposal_id": pid,
                "proposal_title": f"제안 {idx + 1}",
                "decision": dec,
                "reviewer_label": "liveops-lead",
                "note": f"검토 메모 {dec}",
            },
        )
        assert res.status_code == 201
        assert res.json()["decision"] == dec

    ctx = client.get(
        "/api/v1/proposals/context?source_type=synthetic&source_id=eval_activity_drop&days=14"
    ).json()
    assert len(ctx["decisions"]) == 3


def test_proposals_reject_forecast_numbers_unknown_event_id_and_unavailable_metric() -> None:
    bad_cases = [
        # 1. Forecast number in rationale
        lambda p: p["proposals"][0].__setitem__(
            "rationale", "이 이벤트를 열면 DAU가 예상 +25% 상승할 것입니다."
        ),
        # 2. Unknown past event ID
        lambda p: p["proposals"][0].__setitem__("evidence_event_ids", ["LOP-DOES-NOT-EXIST"]),
        # 3. Unavailable metric cited (event_participation_rate)
        lambda p: p["proposals"][0].__setitem__("target_metric_id", "event_participation_rate"),
        # 4. Forecast number in summary
        lambda p: p.__setitem__("summary", "이 제안으로 DAU가 예상 +15% 상승할 전망입니다."),
        # 5. Forecast number in risks
        lambda p: p["proposals"][0].__setitem__("risks", ["기대 10~20% 상승 미달 가능"]),
        # 6. Non-regex phrasing ("15% 늘 것으로 보입니다") — fixed in 1-6 via free-text numeric ban
        lambda p: p["proposals"][0].__setitem__(
            "rationale", "접속 유저가 15% 늘 것으로 보입니다."
        ),
    ]

    for mutate in bad_cases:
        parsed = json.loads(_valid_proposals_payload())
        mutate(parsed)
        provider = FakeProposalProvider(
            lambda _m, _p, text=json.dumps(parsed, ensure_ascii=False): ProviderCallResult(
                stop_reason="end_turn",
                raw_text=text,
                input_tokens=900,
                output_tokens=300,
            )
        )
        client, _ = _setup_client(ai_enabled=True, provider=provider)
        res = client.post(
            "/api/v1/proposals/generate",
            json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
        )
        assert res.status_code == 422
        assert res.json()["detail"]["code"] == "proposal_verification_failed"


def test_proposals_reject_future_event_as_past_and_unknown_decision_404() -> None:
    from app.domain.proposals import assess_proposal_sufficiency
    from app.domain.trends import build_trend_snapshot, get_synthetic_trend_bundle
    from app.schemas.trends import LiveOpsEventSummary

    bundle = get_synthetic_trend_bundle("eval_normal")
    assert bundle is not None
    snap = build_trend_snapshot(bundle)
    # Replace all liveops events with a strictly future event (start_day > latest_day_index)
    snap_future_only = snap.model_copy(
        update={
            "liveops_events": [
                LiveOpsEventSummary(
                    liveops_id="LOP-FUTURE",
                    event_kind="promo",
                    title="예정된 미래 이벤트",
                    start_day=snap.latest_day_index + 3,
                    end_day=snap.latest_day_index + 5,
                    reward_multiplier=1.5,
                )
            ]
        }
    )
    is_insuf, reason = assess_proposal_sufficiency(snap_future_only)
    assert is_insuf is True
    assert reason is not None and "과거" in reason

    # Decision against non-existent proposal_id must return 404 (not 201)
    client, _ = _setup_client(ai_enabled=False, provider=None)
    res = client.post(
        "/api/v1/proposals/decisions",
        json={
            "snapshot_id": "TRD-UNKNOWN",
            "proposal_id": "PROP-DOES-NOT-EXIST",
            "proposal_title": "없는 제안",
            "decision": "adopted",
            "reviewer_label": "ops-lead",
            "note": "",
        },
    )
    assert res.status_code == 404
    assert res.json()["detail"]["code"] == "proposal_not_found"
