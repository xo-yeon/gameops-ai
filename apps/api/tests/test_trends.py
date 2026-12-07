import json
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.api.v1.datalab import get_datalab_client
from app.core.config import Settings
from app.db.base import Base, get_db
from app.db.models import AiCallLedgerRow
from app.main import create_app
from app.services.ai_provider import ProviderCallResult
from app.services.datalab_client import DataLabClient


class FakeTrendProvider:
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
        self.calls.append(
            {
                "model": model,
                "user_prompt": user_prompt,
                "effort": effort,
                "max_tokens": max_tokens,
            }
        )
        return self._handler(model, user_prompt)


def _setup_client(
    *,
    ai_enabled: bool = True,
    provider: FakeTrendProvider | None = None,
    datalab_client: DataLabClient | None = None,
):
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
    if datalab_client is not None:
        app.dependency_overrides[get_datalab_client] = lambda: datalab_client
    return TestClient(app), TestingSessionLocal


def test_five_fixed_eval_presets_aggregation_and_unavailable_metrics() -> None:
    client, _ = _setup_client(ai_enabled=False)
    sources = client.get("/api/v1/trends/sources").json()
    preset_ids = [p["source_id"] for p in sources["synthetic_presets"]]
    assert preset_ids == [
        "eval_normal",
        "eval_activity_drop",
        "eval_reward_duplicate",
        "eval_insufficient",
        "eval_prompt_injection",
    ]

    # Activity drop case
    drop = client.get(
        "/api/v1/trends/snapshot?source_type=synthetic&source_id=eval_activity_drop&days=14"
    ).json()["snapshot"]
    assert drop["is_insufficient_data"] is False
    by_id = {m["metric_id"]: m for m in drop["metrics"]}
    assert by_id["event_participation_rate"]["available"] is False
    assert "자료 없음" in (by_id["event_participation_rate"]["unavailable_reason"] or "")
    assert by_id["dau"]["available"] is True
    assert by_id["dau"]["latest_value"] == 66.0
    assert by_id["dau"]["vs_7d_avg_pct"] < -30.0
    assert by_id["stage_failure_rate"]["latest_value"] == 58.0
    assert len(drop["priority_items"]) > 0

    # Insufficient data case
    insuf = client.get(
        "/api/v1/trends/snapshot?source_type=synthetic&source_id=eval_insufficient&days=14"
    ).json()["snapshot"]
    assert insuf["is_insufficient_data"] is True
    insuf_metrics = {m["metric_id"]: m for m in insuf["metrics"]}
    assert insuf_metrics["stage_failure_rate"]["available"] is False
    assert insuf_metrics["purchase_count"]["available"] is False
    assert insuf_metrics["purchase_amount_usd"]["available"] is False


def test_datalab_trend_bundle_handles_missing_days_and_empty_domains() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/v1/worlds":
            return httpx.Response(
                200,
                json={
                    "worlds": [
                        {
                            "world_id": "w_trend",
                            "name": "Lab World",
                            "epoch_start_utc": "2026-11-01T00:00:00Z",
                            "next_day_index": 5,
                        }
                    ]
                },
            )
        if path == "/api/v1/worlds/w_trend/metrics/daily":
            # Day 2 missing + Day 4 has dau=0 with positive supply (defect)
            return httpx.Response(
                200,
                json={
                    "world_id": "w_trend",
                    "metrics": [
                        {"day_index": 0, "dau": 50, "sessions": 90, "currency_supply": 5000, "currency_sink": 3000},
                        {"day_index": 1, "dau": 52, "sessions": 95, "currency_supply": 5100, "currency_sink": 3100},
                        {"day_index": 3, "dau": 48, "sessions": 85, "currency_supply": 4900, "currency_sink": 2900},
                        {"day_index": 4, "dau": 0, "sessions": 0, "currency_supply": 1200, "currency_sink": 0},
                    ],
                },
            )
        if path.endswith("/liveops-events"):
            return httpx.Response(
                200,
                json={
                    "world_id": "w_trend",
                    "items": [
                        {
                            "liveops_id": "LOP-1",
                            "event_kind": "double_reward",
                            "title": "주말 보너스",
                            "start_day": 1,
                            "end_day": 3,
                            "start_tick": 86400,
                            "reward_multiplier": 2.0,
                        }
                    ],
                    "next_after": None,
                    "has_more": False,
                },
            )
        # Empty stage-attempts, purchases, patches
        return httpx.Response(
            200,
            json={"world_id": "w_trend", "items": [], "next_after": None, "has_more": False},
        )

    cfg = Settings(
        datalab_base_url="http://datalab.local",
        datalab_read_key="read-secret",  # type: ignore[arg-type]
    )
    dl_client = DataLabClient(cfg=cfg, transport=httpx.MockTransport(handler))
    client, _ = _setup_client(ai_enabled=False, datalab_client=dl_client)

    res = client.get("/api/v1/trends/snapshot?source_type=datalab&source_id=w_trend&days=14")
    assert res.status_code == 200
    snap = res.json()["snapshot"]
    assert any("누락된 날짜" in w for w in snap["data_warnings"])
    assert any("DAU가 0" in w for w in snap["data_warnings"])
    by_id = {m["metric_id"]: m for m in snap["metrics"]}
    assert by_id["stage_failure_rate"]["available"] is False
    assert by_id["purchase_count"]["available"] is False
    assert by_id["event_participation_rate"]["available"] is False


def test_trend_ai_briefing_verification_cache_and_prompt_injection_guard() -> None:
    def good_handler(_model: str, _prompt: str) -> ProviderCallResult:
        return ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "최근 일자 DAU는 {dau_latest}({dau_vs_7d})이며 스테이지 실패율은 {stage_failure_rate_latest}로 상승했습니다.",
                    "notable_changes": [
                        {
                            "metric_id": "dau",
                            "latest_value": 66.0,
                            "reference_value": 66.0,
                            "change_description": "어제와 동일한 {dau_latest}이며 직전 평균 대비 하락 상태입니다.",
                        },
                        {
                            "metric_id": "stage_failure_rate",
                            "latest_value": 58.0,
                            "reference_value": 58.0,
                            "change_description": "v1.3.0 패치 이후 실패율이 {stage_failure_rate_latest}로 높게 유지 중입니다.",
                        },
                    ],
                    "cause_hypotheses": ["가설: v1.3.0 패치의 Chapter-3 난이도 변경 또는 로그인 오류"],
                    "recommended_checks": ["v1.3.0 클라이언트 로그인 오류 로그 확인"],
                    "limitations": ["DAU 감소는 리텐션이나 이탈 원인의 확정이 아닙니다."],
                },
                ensure_ascii=False,
            ),
            input_tokens=1200,
            output_tokens=400,
        )

    provider = FakeTrendProvider(good_handler)
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)

    # First POST calls provider, renders placeholders from code values, and caches under v2
    r1 = client.post(
        "/api/v1/trends/briefing",
        json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
    )
    assert r1.status_code == 200
    assert r1.json()["metadata"]["cached"] is False
    assert r1.json()["metadata"]["prompt_version"] == "trend-briefing-v2"
    assert "66명" in r1.json()["briefing"]["summary"]
    assert "58%" in r1.json()["briefing"]["summary"]
    assert len(provider.calls) == 1

    # Second POST hits cache -> 0 new calls
    r2 = client.post(
        "/api/v1/trends/briefing",
        json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
    )
    assert r2.status_code == 200
    assert r2.json()["metadata"]["cached"] is True
    assert len(provider.calls) == 1

    # Shared ledger recorded the call
    with SessionLocal() as db:
        rows = db.scalars(select(AiCallLedgerRow)).all()
        assert len(rows) == 1
        assert rows[0].feature_type == "trend_briefing"
        assert rows[0].status == "succeeded"

    # Prompt-injected bad numeric output must be rejected (422)
    bad_provider = FakeTrendProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "DAU가 99999명입니다.",
                    "notable_changes": [
                        {
                            "metric_id": "dau",
                            "latest_value": 99999,
                            "reference_value": None,
                            "change_description": "주입된 숫자",
                        }
                    ],
                    "cause_hypotheses": ["가설"],
                    "recommended_checks": ["확인"],
                    "limitations": ["한계"],
                },
                ensure_ascii=False,
            ),
            input_tokens=800,
            output_tokens=200,
        )
    )
    client_bad, _ = _setup_client(ai_enabled=True, provider=bad_provider)
    res_bad = client_bad.post(
        "/api/v1/trends/briefing",
        json={"source_type": "synthetic", "source_id": "eval_prompt_injection", "days": 10},
    )
    assert res_bad.status_code == 422
    assert res_bad.json()["detail"]["code"] == "citation_verification_failed"

    # Insufficient data: assertive notable_changes rejected, honest empty notable_changes passes
    assertive_provider = FakeTrendProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "DAU가 상승 추세로 확정되었습니다.",
                    "notable_changes": [
                        {
                            "metric_id": "dau",
                            "latest_value": 48,
                            "reference_value": 45,
                            "change_description": "확실한 성장",
                        }
                    ],
                    "cause_hypotheses": [],
                    "recommended_checks": [],
                    "limitations": ["없음"],
                },
                ensure_ascii=False,
            ),
            input_tokens=600,
            output_tokens=150,
        )
    )
    client_insuf_bad, _ = _setup_client(ai_enabled=True, provider=assertive_provider)
    assert (
        client_insuf_bad.post(
            "/api/v1/trends/briefing",
            json={"source_type": "synthetic", "source_id": "eval_insufficient", "days": 14},
        ).status_code
        == 422
    )

    honest_provider = FakeTrendProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "집계 일수가 {window_days}뿐이어서 동향 변화를 판단하기에 자료가 부족합니다.",
                    "notable_changes": [],
                    "cause_hypotheses": [],
                    "recommended_checks": ["충분한 완료 일자를 확보한 뒤 다시 집계하세요."],
                    "limitations": ["자료 부족으로 직전 평균 대비 판단 불가"],
                },
                ensure_ascii=False,
            ),
            input_tokens=600,
            output_tokens=150,
        )
    )
    client_insuf_ok, _ = _setup_client(ai_enabled=True, provider=honest_provider)
    r_ok = client_insuf_ok.post(
        "/api/v1/trends/briefing",
        json={"source_type": "synthetic", "source_id": "eval_insufficient", "days": 14},
    )
    assert r_ok.status_code == 200
    assert "2일" in r_ok.json()["briefing"]["summary"]


def test_trend_briefing_rejects_fabricated_numbers_in_summary_and_unavailable_placeholder() -> None:
    # 1. Even with matching notable_changes, fabricated digits in summary must fail 422
    fab_provider = FakeTrendProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "DAU가 9999명으로 폭등했고 매출이 40% 상승했습니다.",
                    "notable_changes": [
                        {
                            "metric_id": "dau",
                            "latest_value": 66.0,
                            "reference_value": 66.0,
                            "change_description": "하락 유지",
                        }
                    ],
                    "cause_hypotheses": ["가설"],
                    "recommended_checks": ["확인"],
                    "limitations": ["한계"],
                },
                ensure_ascii=False,
            ),
            input_tokens=800,
            output_tokens=200,
        )
    )
    client_fab, _ = _setup_client(ai_enabled=True, provider=fab_provider)
    assert (
        client_fab.post(
            "/api/v1/trends/briefing",
            json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
        ).status_code
        == 422
    )

    # 2. Placeholder referencing unavailable metric (event_participation_rate) must fail 422
    unavail_provider = FakeTrendProvider(
        lambda _m, _p: ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(
                {
                    "summary": "이벤트 참여율은 {event_participation_rate_latest}입니다.",
                    "notable_changes": [],
                    "cause_hypotheses": ["가설"],
                    "recommended_checks": ["확인"],
                    "limitations": ["한계"],
                },
                ensure_ascii=False,
            ),
            input_tokens=800,
            output_tokens=200,
        )
    )
    client_unavail, _ = _setup_client(ai_enabled=True, provider=unavail_provider)
    assert (
        client_unavail.post(
            "/api/v1/trends/briefing",
            json={"source_type": "synthetic", "source_id": "eval_activity_drop", "days": 14},
        ).status_code
        == 422
    )
