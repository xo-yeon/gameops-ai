import json
from pathlib import Path
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.v1.datalab import get_datalab_client
from app.core.config import Settings
from app.db.base import Base, get_db
from app.main import create_app
from app.services.datalab_client import DataLabClient

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"
TEST_WORLD = {
    "world_id": "w_alpha",
    "name": "Alpha Test World",
    "epoch_start_utc": "2026-12-01T00:00:00Z",
    "next_day_index": 40,
}


def _make_client(
    *,
    base_url: str | None = "http://datalab.test:8100",
    read_key: str | None = "gdl-read-secret",
    handler=None,
) -> TestClient:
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

    cfg = Settings(
        datalab_base_url=base_url,
        datalab_read_key=read_key,  # type: ignore[arg-type]
        _env_file=None,  # type: ignore[call-arg]
    )
    transport = httpx.MockTransport(handler) if handler else None
    dl_client = DataLabClient(cfg=cfg, transport=transport)

    def override_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_datalab_client] = lambda: dl_client
    return TestClient(app)


def test_datalab_not_configured_allows_normal_app_and_returns_503() -> None:
    client = _make_client(base_url=None, read_key=None)

    st = client.get("/api/v1/datalab/status")
    assert st.status_code == 200
    assert st.json()["configured"] is False

    # Fixtures still work when datalab is unconfigured
    assert client.get("/api/v1/fixtures").status_code == 200

    res = client.get("/api/v1/datalab/worlds")
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "not_configured"


def test_datalab_worlds_and_analyze_default_14_days() -> None:
    obs_fixture = json.loads(
        (FOUNDATION_DIR / "fixtures" / "02_activity_drop_supply_concentration.json").read_text(
            encoding="utf-8"
        )
    )
    gdl_obs = {
        "schema_version": obs_fixture["schema_version"],
        "source": "synthetic",
        "epoch_start_utc": "2026-12-07T00:00:00Z",
        "until_tick": 14 * 86_400,
        "users": obs_fixture["users"],
        "events": obs_fixture["events"],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == "Bearer gdl-read-secret"
        if request.url.path == "/api/v1/worlds":
            return httpx.Response(
                200,
                json={"worlds": [dict(TEST_WORLD, next_day_index=20)]},
            )
        if request.url.path == "/api/v1/worlds/w_alpha/observations":
            # Default last 14 days for next_day_index=20 -> from_day=6, to_day=19
            assert request.url.params["from_day"] == "6"
            assert request.url.params["to_day"] == "19"
            return httpx.Response(200, json=gdl_obs)
        return httpx.Response(404)

    client = _make_client(handler=handler)

    worlds = client.get("/api/v1/datalab/worlds")
    assert worlds.status_code == 200
    assert worlds.json()["worlds"][0]["world_id"] == "w_alpha"

    res = client.post("/api/v1/datalab/analyze", json={"world_id": "w_alpha"})
    assert res.status_code == 200
    body = res.json()
    assert body["persisted"] is True
    assert body["report"]["status"] == "review_needed"
    assert "w_alpha" in (body["report"]["dataset_label"] or "")
    assert body["report"]["epoch_start_utc"] == "2026-12-07T00:00:00Z"
    assert body["report"]["observation_window"]["completed_utc_days"] == 14
    assert client.get(f"/api/v1/reports/{body['report']['report_id']}").json() == body


def test_datalab_error_mapping_timeout_auth_range_format() -> None:
    # 1. Timeout
    def timeout_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout", request=request)

    c_timeout = _make_client(handler=timeout_handler)
    r_to = c_timeout.get("/api/v1/datalab/worlds")
    assert r_to.status_code == 504
    assert r_to.json()["detail"]["code"] == "timeout"

    # 2. Auth failed (401)
    c_auth = _make_client(handler=lambda _r: httpx.Response(401, json={"detail": "Invalid token"}))
    r_auth = c_auth.get("/api/v1/datalab/worlds")
    assert r_auth.status_code == 502
    assert r_auth.json()["detail"]["code"] == "auth_failed"

    # 3. Range exceeded (client-side > 31 days & upstream 400)
    def range_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/worlds":
            return httpx.Response(200, json={"worlds": [TEST_WORLD]})
        return httpx.Response(400, json={"detail": "Range exceeds 100,000 events"})

    c_range = _make_client(handler=range_handler)
    r_rng1 = c_range.post(
        "/api/v1/datalab/analyze",
        json={"world_id": "w_alpha", "from_day": 0, "to_day": 35},
    )
    assert r_rng1.status_code == 400
    assert r_rng1.json()["detail"]["code"] == "range_exceeded"

    r_rng2 = c_range.post(
        "/api/v1/datalab/analyze",
        json={"world_id": "w_alpha", "from_day": 0, "to_day": 13},
    )
    assert r_rng2.status_code == 400
    assert r_rng2.json()["detail"]["code"] == "range_exceeded"

# Each response is valid JSON, but violates the source's observation contract.
@pytest.mark.parametrize(
    "changes",
    [
        {"seed": 999},
        {"source": "approved_readonly"},
        {"until_tick": 7 * 86_400},
        {"epoch_start_utc": "2026-02-31T00:00:00Z"},
        {"epoch_start_utc": "2026-12-01T00:00:00Z"},
    ],
)
def test_datalab_rejects_bundle_that_does_not_match_requested_window(changes):
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/worlds":
            return httpx.Response(200, json={"worlds": [TEST_WORLD]})
        payload = {
            "schema_version": "portfolio-observations-1",
            "source": "synthetic",
            "epoch_start_utc": "2026-12-07T00:00:00Z",
            "until_tick": 14 * 86_400,
            "users": [],
            "events": [],
        }
        return httpx.Response(200, json=payload | changes)

    client = _make_client(handler=handler)
    response = client.post(
        "/api/v1/datalab/analyze",
        json={"world_id": "w_alpha", "from_day": 6, "to_day": 19},
    )
    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "format_mismatch"
    assert client.get("/api/v1/reports").json() == []


def test_datalab_empty_world_rejected_before_observation_request():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/worlds"
        return httpx.Response(200, json={"worlds": [dict(TEST_WORLD, next_day_index=0)]})

    client = _make_client(handler=handler)
    response = client.post(
        "/api/v1/datalab/analyze",
        json={"world_id": "w_alpha", "from_day": 0, "to_day": 0},
    )
    assert response.status_code == 400
    assert response.json()["detail"]["code"] == "range_exceeded"
