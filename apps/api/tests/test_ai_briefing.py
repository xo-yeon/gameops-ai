import json
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path
from threading import Event
from typing import Any
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.core.config import Settings
from app.db.base import Base, get_db
from app.db.models import AiCallLedgerRow
from app.main import create_app
from app.repositories.ai_repository import AiRepository, BudgetExceededError
from app.services.ai_provider import ProviderCallResult, ProviderTimeoutError

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"


class FakeBriefingProvider:
    provider_name = "fake-anthropic"

    def __init__(self, handler) -> None:
        self._handler = handler
        self.calls: list[dict[str, Any]] = []

    def generate_briefing(
        self,
        *,
        model: str,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        max_tokens: int,
        effort: str,
    ) -> ProviderCallResult:
        self.calls.append(
            {
                "model": model,
                "max_tokens": max_tokens,
                "effort": effort,
                "user_prompt": user_prompt,
            }
        )
        return self._handler(model, user_prompt)


def _setup_client(
    *,
    ai_enabled: bool = True,
    monthly_cap_krw: float = 5000.0,
    provider: FakeBriefingProvider | None = None,
    database_url: str = "sqlite:///:memory:",
):
    pool_options = {"poolclass": StaticPool} if database_url.endswith(":memory:") else {}
    engine = create_engine(database_url, connect_args={"check_same_thread": False}, **pool_options)
    TestingSessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    Base.metadata.create_all(bind=engine)
    app = create_app()

    cfg = Settings(
        ai_enabled=ai_enabled,
        ai_monthly_cap_krw=monthly_cap_krw,
        usd_krw_rate=1600.0,
        anthropic_api_key=None,
    )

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


def test_concurrent_same_briefing_only_calls_provider_once(tmp_path):
    entered = Event()
    release = Event()
    report = {}

    def generate(*_):
        entered.set()
        assert release.wait(5)
        return ProviderCallResult("end_turn", _valid_briefing_json(report), 1000, 500)

    provider = FakeBriefingProvider(generate)
    client, sessions = _setup_client(
        provider=provider, database_url=f"sqlite:///{tmp_path / 'ai.sqlite'}"
    )
    report.update(_seed_sample_02(client))
    url = f"/api/v1/reports/{report['report_id']}/briefing"
    with ThreadPoolExecutor(max_workers=2) as executor:
        first = executor.submit(client.post, url)
        try:
            assert entered.wait(5)
            second = client.post(url)
            assert second.status_code == 409
            assert second.json()["detail"]["code"] == "briefing_in_progress"
        finally:
            release.set()
        assert first.result(timeout=5).status_code == 200

    assert client.post(url).json()["metadata"]["cached"] is True
    assert len(provider.calls) == 1
    with sessions() as db:
        assert len(db.scalars(select(AiCallLedgerRow)).all()) == 1


def _reserve_in_worker(url, report_id, ready, spent_read, release, results):
    class ObservedRepository(AiRepository):
        def get_month_spent_krw(self, utc_month=None):
            spent = super().get_month_spent_krw(utc_month)
            spent_read.set()
            if release is not None and not release.wait(8):
                raise TimeoutError("test did not release the first reservation")
            return spent

    with Session(create_engine(url)) as db:
        ready.set()
        try:
            ObservedRepository(db).reserve_budget_call(
                report_id=report_id,
                provider="fake",
                model="model",
                prompt_version="1",
                reserved_usd=2,
                reserved_krw=3200,
                usd_krw_rate=1600,
                monthly_cap_krw=5000,
                utc_month="2026-12",
            )
        except BudgetExceededError:
            results.put("blocked")
        else:
            results.put("reserved")


def test_budget_reservation_serializes_separate_processes(tmp_path):
    url = f"sqlite:///{tmp_path / 'budget.sqlite'}"
    with create_engine(url).begin() as connection:
        Base.metadata.create_all(connection)

    ctx = get_context("spawn")
    ready, first_read, second_read, release = (ctx.Event() for _ in range(4))
    results = ctx.Queue()
    first = ctx.Process(
        target=_reserve_in_worker, args=(url, "first", ready, first_read, release, results)
    )
    second_ready = ctx.Event()
    second = ctx.Process(
        target=_reserve_in_worker, args=(url, "second", second_ready, second_read, None, results)
    )
    first.start()
    try:
        assert first_read.wait(5)
        second.start()
        assert second_ready.wait(5)
        assert not second_read.wait(0.3)
    finally:
        release.set()
        for worker in (first, second):
            if worker.pid is not None:
                worker.join(8)
                if worker.is_alive():
                    worker.terminate()
                    worker.join()
    assert first.exitcode == second.exitcode == 0
    assert sorted(results.get(timeout=1) for _ in range(2)) == ["blocked", "reserved"]
    with Session(create_engine(url)) as db:
        assert AiRepository(db).get_month_spent_krw("2026-12") == 3200


def _seed_sample_02(client: TestClient) -> dict[str, Any]:
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "02_activity_drop_supply_concentration.json").read_text(
            encoding="utf-8"
        )
    )
    res = client.post("/api/v1/reports/analyze", json=raw)
    assert res.status_code == 200
    return res.json()["report"]


def _valid_briefing_json(report: dict[str, Any]) -> str:
    first_cand = report["anomaly_candidates"][0]
    payload = {
        "summary": "v1.1.0 패치 이후 완료 3일 평균 DAU 감소와 소수 계정 재화 공급 집중 후보가 관측되었습니다.",
        "findings": [
            {
                "candidate_id": first_cand["candidate_id"],
                "explanation": "기준 완료 3일 대비 최근 완료 3일 DAU가 감소했습니다.",
                "possible_causes": [
                    "가설: v1.1.0 패치 이후 로그인/클라이언트 접속 실패 가능성",
                    "가설: 세션 수집 이벤트 누락 가능성",
                ],
                "recommended_checks": ["클라이언트 오류 로그 확인"],
                "evidence_event_ids": first_cand["evidence_event_ids"][:2],
            }
        ],
        "limitations": ["이탈 원인이나 인플레이션의 확정이 아닙니다."],
    }
    return json.dumps(payload, ensure_ascii=False)


def test_ai_disabled_returns_503_and_zero_calls() -> None:
    provider = FakeBriefingProvider(lambda *_: (_ for _ in ()).throw(AssertionError("Must not call")))
    client, _ = _setup_client(ai_enabled=False, provider=provider)
    report = _seed_sample_02(client)

    status = client.get("/api/v1/ai/status").json()
    assert status["enabled"] is False
    assert status["ready"] is False

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "ai_disabled"
    assert len(provider.calls) == 0


def test_ai_briefing_success_and_cache_hit() -> None:
    report_holder: dict[str, Any] = {}

    def ok_handler(_model: str, _prompt: str) -> ProviderCallResult:
        return ProviderCallResult(
            stop_reason="end_turn",
            raw_text=_valid_briefing_json(report_holder["report"]),
            input_tokens=1500,
            output_tokens=600,
        )

    provider = FakeBriefingProvider(ok_handler)
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)
    report = _seed_sample_02(client)
    report_holder["report"] = report

    # Initial GET returns null briefing without calling provider
    pre = client.get(f"/api/v1/reports/{report['report_id']}/briefing")
    assert pre.status_code == 200
    assert pre.json()["briefing"] is None
    assert len(provider.calls) == 0

    # First POST calls provider with effort="low" and max_tokens=4000
    r1 = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["metadata"]["cached"] is False
    assert b1["metadata"]["input_tokens"] == 1500
    assert b1["metadata"]["output_tokens"] == 600
    assert b1["metadata"]["estimated_krw"] > 0
    assert len(provider.calls) == 1
    assert provider.calls[0]["effort"] == "low"
    assert provider.calls[0]["max_tokens"] == 4000
    assert "raw_events" not in provider.calls[0]["user_prompt"]

    # Second POST hits cache -> zero additional provider calls
    r2 = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert r2.status_code == 200
    assert r2.json()["metadata"]["cached"] is True
    assert len(provider.calls) == 1

    # Ledger recorded 1 succeeded call
    db = SessionLocal()
    rows = db.scalars(select(AiCallLedgerRow)).all()
    assert len(rows) == 1
    assert rows[0].status == "succeeded"
    assert rows[0].actual_krw is not None
    db.close()


def test_ai_briefing_rejects_invalid_and_cross_candidate_citations() -> None:
    report_holder: dict[str, Any] = {}

    def bad_citation_handler(_model: str, _prompt: str) -> ProviderCallResult:
        c0 = report_holder["report"]["anomaly_candidates"][0]
        c1 = report_holder["report"]["anomaly_candidates"][1]
        # Cite an event_id that belongs to c1 inside c0's finding -> must reject!
        foreign_eid = next(
            eid for eid in c1["evidence_event_ids"] if eid not in c0["evidence_event_ids"]
        )
        payload = {
            "summary": "요약",
            "findings": [
                {
                    "candidate_id": c0["candidate_id"],
                    "explanation": "설명",
                    "possible_causes": ["가설 1"],
                    "recommended_checks": ["확인 1"],
                    "evidence_event_ids": [foreign_eid],
                }
            ],
            "limitations": ["한계"],
        }
        return ProviderCallResult(
            stop_reason="end_turn",
            raw_text=json.dumps(payload, ensure_ascii=False),
            input_tokens=1000,
            output_tokens=300,
        )

    provider = FakeBriefingProvider(bad_citation_handler)
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)
    report = _seed_sample_02(client)
    report_holder["report"] = report

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert res.status_code == 422
    assert res.json()["detail"]["code"] == "citation_verification_failed"

    # Must NOT be cached, and ledger must record citation_failed with actual cost
    cached = client.get(f"/api/v1/reports/{report['report_id']}/briefing").json()
    assert cached["briefing"] is None

    db = SessionLocal()
    rows = db.scalars(select(AiCallLedgerRow)).all()
    assert len(rows) == 1
    assert rows[0].status == "citation_failed"
    assert rows[0].actual_krw is not None
    db.close()


def test_ai_briefing_refusal_and_max_tokens_fail() -> None:
    for stop_reason in ("refusal", "max_tokens"):
        provider = FakeBriefingProvider(
            lambda _m, _p, sr=stop_reason: ProviderCallResult(
                stop_reason=sr,
                raw_text="{}",
                input_tokens=800,
                output_tokens=100,
            )
        )
        client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)
        report = _seed_sample_02(client)

        res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
        assert res.status_code == 422
        assert res.json()["detail"]["code"] == f"stop_reason_{stop_reason}"

        db = SessionLocal()
        rows = db.scalars(select(AiCallLedgerRow)).all()
        assert rows[0].status == stop_reason
        db.close()


def test_ai_briefing_timeout_keeps_reserved_budget() -> None:
    def timeout_handler(_model: str, _prompt: str):
        raise ProviderTimeoutError("timed out")

    provider = FakeBriefingProvider(timeout_handler)
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)
    report = _seed_sample_02(client)

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert res.status_code == 504
    assert res.json()["detail"]["code"] == "provider_timeout"

    db = SessionLocal()
    rows = db.scalars(select(AiCallLedgerRow)).all()
    assert len(rows) == 1
    assert rows[0].status == "timeout"
    assert rows[0].actual_krw is None
    assert rows[0].reserved_krw > 0
    reserved = rows[0].reserved_krw
    db.close()

    # Budget summary still counts reserved_krw for unknown-usage failure
    status = client.get("/api/v1/ai/status").json()
    assert status["budget"]["month_spent_krw"] == reserved

    usage = client.get("/api/v1/ai/usage").json()
    assert usage["total_calls_in_month"] == 1
    assert usage["succeeded_calls_in_month"] == 0
    assert len(usage["ledger"]) == 1
    assert usage["ledger"][0]["status"] == "timeout"
    assert usage["ledger"][0]["effective_krw"] == reserved


def test_ai_briefing_budget_cap_blocks_call() -> None:
    def unexpected_call(*_):
        raise AssertionError("A denied reservation must not call the provider")

    provider = FakeBriefingProvider(unexpected_call)
    client, _ = _setup_client(ai_enabled=True, monthly_cap_krw=10.0, provider=provider)
    report = _seed_sample_02(client)

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert res.status_code == 429
    assert res.json()["detail"]["code"] == "budget_exceeded"
    assert len(provider.calls) == 0


def test_ai_briefing_rejects_non_synthetic_report() -> None:
    provider = FakeBriefingProvider(lambda *_: (_ for _ in ()).throw(AssertionError("Must not call")))
    client, _ = _setup_client(ai_enabled=True, provider=provider)
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "01_normal_baseline.json").read_text(encoding="utf-8")
    )
    raw["source"] = "approved_readonly"
    report = client.post("/api/v1/reports/analyze", json=raw).json()["report"]

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert res.status_code == 400
    assert res.json()["detail"]["code"] == "non_synthetic_forbidden"
    assert len(provider.calls) == 0


def test_settings_reads_unprefixed_anthropic_api_key(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test-secret-value")
    cfg = Settings(_env_file=None)  # type: ignore[call-arg]
    assert cfg.anthropic_api_key is not None
    assert cfg.anthropic_api_key.get_secret_value() == "sk-ant-test-secret-value"
    assert "sk-ant-test-secret-value" not in repr(cfg)


def test_anthropic_provider_no_retry_on_timeout_keeps_single_reservation() -> None:
    """Regression test: SDK must NOT silently retry after a timeout (max_retries=0)."""
    import httpx2
    from app.services.ai_provider import AnthropicBriefingProvider

    attempts = 0

    def timeout_transport(request: httpx2.Request) -> httpx2.Response:
        nonlocal attempts
        attempts += 1
        raise httpx2.ReadTimeout("simulated timeout", request=request)

    mock_http = httpx2.Client(transport=httpx2.MockTransport(timeout_transport))
    provider = AnthropicBriefingProvider(
        api_key="sk-ant-fake-test-key",
        timeout_seconds=1.0,
        http_client=mock_http,
    )
    client, SessionLocal = _setup_client(ai_enabled=True, provider=provider)  # type: ignore[arg-type]
    report = _seed_sample_02(client)

    res = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    mock_http.close()

    assert res.status_code == 504
    assert res.json()["detail"]["code"] == "provider_timeout"
    assert attempts == 1  # Strictly 1 attempt, zero SDK retries

    with SessionLocal() as db:
        rows = db.scalars(select(AiCallLedgerRow)).all()
        assert len(rows) == 1
        assert rows[0].status == "timeout"
        assert rows[0].actual_krw is None
        assert rows[0].reserved_krw > 0
        reserved = rows[0].reserved_krw

    status = client.get("/api/v1/ai/status").json()
    assert status["budget"]["month_spent_krw"] == reserved

    usage = client.get("/api/v1/ai/usage").json()
    assert usage["total_calls_in_month"] == 1
    assert usage["succeeded_calls_in_month"] == 0
    assert len(usage["ledger"]) == 1
    assert usage["ledger"][0]["status"] == "timeout"
    assert usage["ledger"][0]["effective_krw"] == reserved


def test_all_ai_json_schemas_match_anthropic_structured_output_rules() -> None:
    """All JSON schemas passed to output_config.format must be accepted verbatim by anthropic.transform_schema."""
    import anthropic
    from app.domain.proposals import PROPOSAL_JSON_SCHEMA
    from app.domain.trends import TREND_BRIEFING_JSON_SCHEMA
    from app.services.ai_service import BRIEFING_JSON_SCHEMA

    for schema in (BRIEFING_JSON_SCHEMA, TREND_BRIEFING_JSON_SCHEMA, PROPOSAL_JSON_SCHEMA):
        assert anthropic.transform_schema(schema) == schema


def test_ai_status_auto_disables_when_monthly_cap_reached() -> None:
    """Once monthly spend reaches the 10,000 KRW cap, status automatically flips to enabled=False, ready=False."""
    from datetime import datetime, timezone

    assert Settings(_env_file=None).ai_monthly_cap_krw == 10000.0  # type: ignore[call-arg]

    provider = FakeBriefingProvider(
        lambda *_: (_ for _ in ()).throw(AssertionError("Must not call provider once cap is reached"))
    )
    client, SessionLocal = _setup_client(ai_enabled=True, monthly_cap_krw=10000.0, provider=provider)
    report = _seed_sample_02(client)

    # Before hitting cap: enabled=True, ready=True
    before = client.get("/api/v1/ai/status").json()
    assert before["enabled"] is True
    assert before["ready"] is True
    assert before["budget"]["monthly_cap_krw"] == 10000.0

    # Insert ledger spend totaling 10,000 KRW for current UTC month
    now = datetime.now(timezone.utc)
    with SessionLocal() as db:
        db.add(
            AiCallLedgerRow(
                called_at_utc=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                utc_month=now.strftime("%Y-%m"),
                feature_type="report_briefing",
                target_id=report["report_id"],
                report_id=report["report_id"],
                provider="anthropic",
                model="claude-sonnet-5-5",
                prompt_version="briefing-v1",
                input_tokens=10000,
                output_tokens=5000,
                reserved_usd=6.25,
                reserved_krw=10000.0,
                actual_usd=6.25,
                actual_krw=10000.0,
                usd_krw_rate=1600.0,
                status="succeeded",
                error_code=None,
            )
        )
        db.commit()

    # After hitting cap: enabled automatically flips to False, ready=False
    after = client.get("/api/v1/ai/status").json()
    assert after["enabled"] is False
    assert after["ready"] is False
    assert after["budget"]["month_remaining_krw"] == 0.0
    assert after["reason"] is not None and "자동으로 비활성화" in after["reason"]

    # Calling endpoint is blocked with 429 and 0 provider calls
    blocked = client.post(f"/api/v1/reports/{report['report_id']}/briefing")
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "budget_exceeded"
    assert len(provider.calls) == 0
