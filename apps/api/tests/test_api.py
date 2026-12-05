import json
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base, get_db
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"


def _make_test_client() -> TestClient:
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

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_health_and_fixtures_endpoints() -> None:
    client = _make_test_client()

    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    fixtures_res = client.get("/api/v1/fixtures")
    assert fixtures_res.status_code == 200
    fixtures = fixtures_res.json()
    ids = {f["fixture_id"] for f in fixtures}
    assert "01_normal_baseline" in ids
    assert "02_activity_drop_supply_concentration" in ids
    assert "03_quality_edge_cases" in ids
    assert "04_insufficient_data" in ids
    assert "example_input" in ids

    one = client.get("/api/v1/fixtures/02_activity_drop_supply_concentration")
    assert one.status_code == 200
    assert one.json()["schema_version"] == "portfolio-observations-1"


def test_analyze_persist_reload_and_triage_workflow() -> None:
    client = _make_test_client()
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "02_activity_drop_supply_concentration.json").read_text(
            encoding="utf-8"
        )
    )

    res = client.post("/api/v1/reports/analyze", json=raw)
    assert res.status_code == 200
    body = res.json()
    assert body["persisted"] is True
    report = body["report"]
    report_id = report["report_id"]
    first_cand_id = report["anomaly_candidates"][0]["candidate_id"]

    # Re-submitting identical input returns same report_id
    res2 = client.post("/api/v1/reports/analyze", json=raw)
    assert res2.status_code == 200
    assert res2.json()["report"]["report_id"] == report_id

    # Add operator triage verdict
    triage_res = client.post(
        f"/api/v1/reports/{report_id}/triage",
        json={
            "candidate_id": first_cand_id,
            "verdict": "needs_investigation",
            "reviewer_label": "liveops-lead",
            "note": "Check v1.1.0 patch login errors first",
        },
    )
    assert triage_res.status_code == 201
    assert triage_res.json()["verdict"] == "needs_investigation"

    rejected = client.post(
        f"/api/v1/reports/{report_id}/triage",
        json={
            "candidate_id": "unknown-candidate",
            "verdict": "needs_investigation",
            "reviewer_label": "liveops-lead",
            "note": "",
        },
    )
    assert rejected.status_code == 404

    # Reload report & check history + persisted cited raw events
    reloaded = client.get(f"/api/v1/reports/{report_id}")
    assert reloaded.status_code == 200
    reloaded_body = reloaded.json()
    assert len(reloaded_body["triage_records"]) == 1
    assert isinstance(reloaded_body["evidence_events"], list)
    assert len(reloaded_body["evidence_events"]) > 0
    saved_ids = {ev["event_id"] for ev in reloaded_body["evidence_events"]}
    for cand in reloaded_body["report"]["anomaly_candidates"]:
        assert all(eid in saved_ids for eid in cand["evidence_event_ids"])

    history = client.get("/api/v1/reports")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["triage_count"] == 1

    # Filter by status and dataset label query
    assert len(client.get("/api/v1/reports?status=review_needed").json()) == 1
    assert len(client.get("/api/v1/reports?status=normal").json()) == 0
    assert len(client.get("/api/v1/reports?q=Patch").json()) == 1
    assert len(client.get("/api/v1/reports?q=NoSuchDataset").json()) == 0

    # 404 for unknown report_id
    assert client.get("/api/v1/reports/RPT-DOESNOTEXIST").status_code == 404


def test_legacy_report_without_cited_events_returns_null() -> None:
    from app.db.models import ReviewReportRow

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

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "01_normal_baseline.json").read_text(encoding="utf-8")
    )
    raw["events"].append(
        dict(raw["events"][0], event_id="outside-window", virtual_tick=raw["until_tick"] + 1)
    )
    res = client.post("/api/v1/reports/analyze", json=raw)
    assert res.status_code == 200
    assert [ev["event_id"] for ev in res.json()["evidence_events"]] == ["outside-window"]
    report_id = res.json()["report"]["report_id"]

    # Simulate legacy row with cited_events_json = NULL
    db = TestingSessionLocal()
    row = db.get(ReviewReportRow, report_id)
    assert row is not None
    row.cited_events_json = None
    db.commit()
    db.close()

    reloaded = client.get(f"/api/v1/reports/{report_id}")
    assert reloaded.status_code == 200
    assert reloaded.json()["evidence_events"] is None

    # A report created before the fix may have a non-null but incomplete list.
    with TestingSessionLocal.begin() as db:
        db.get(ReviewReportRow, report_id).cited_events_json = "[]"
    res = client.post("/api/v1/reports/analyze", json=raw)
    assert res.json()["report"]["report_id"] == report_id
    assert client.get(f"/api/v1/reports/{report_id}").json()["evidence_events"] == [
        raw["events"][-1]
    ]


def test_analyze_rejects_forbidden_fields_with_422() -> None:
    client = _make_test_client()
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "01_normal_baseline.json").read_text(encoding="utf-8")
    )
    raw["generator_seed"] = 42
    res = client.post("/api/v1/reports/analyze", json=raw)
    assert res.status_code == 422

    del raw["generator_seed"]
    raw["epoch_start_utc"] = "2026-02-31T00:00:00Z"
    assert client.post("/api/v1/reports/analyze", json=raw).status_code == 422

    raw["epoch_start_utc"] = "9999-12-31T00:00:00Z"
    assert client.post("/api/v1/reports/analyze", json=raw).status_code == 422

    raw["epoch_start_utc"] = "2026-01-01T00:00:00Z"
    raw["until_tick"] = 10**12
    assert client.post("/api/v1/reports/analyze", json=raw).status_code == 422


def test_compare_reports_sample_01_vs_02_and_missing_id() -> None:
    client = _make_test_client()
    raw_01 = json.loads(
        (FOUNDATION_DIR / "fixtures" / "01_normal_baseline.json").read_text(encoding="utf-8")
    )
    raw_02 = json.loads(
        (FOUNDATION_DIR / "fixtures" / "02_activity_drop_supply_concentration.json").read_text(
            encoding="utf-8"
        )
    )
    id_01 = client.post("/api/v1/reports/analyze", json=raw_01).json()["report"]["report_id"]
    id_02 = client.post("/api/v1/reports/analyze", json=raw_02).json()["report"]["report_id"]

    cmp_res = client.get(f"/api/v1/reports/compare?a={id_01}&b={id_02}")
    assert cmp_res.status_code == 200
    body = cmp_res.json()
    assert body["report_a"]["status"] == "normal"
    assert body["report_b"]["status"] == "review_needed"
    assert len(body["warnings"]) >= 1  # different input_sha256 warning

    changes = {d["category"]: d["change"] for d in body["anomaly_diffs"]}
    assert changes["activity_drop"] == "added"
    assert changes["currency_supply_surge"] == "added"
    assert changes["supply_concentration"] == "added"
    assert changes["sink_ratio_drop"] == "added"
    assert len(body["daily_metric_diffs"]) == 7
    assert body["daily_metric_diffs"][3]["dau_delta"] == -5  # 6 -> 1 on Day 3

    # Reverse direction shows 'removed'
    rev_res = client.get(f"/api/v1/reports/compare?a={id_02}&b={id_01}")
    assert rev_res.status_code == 200
    rev_changes = {d["category"]: d["change"] for d in rev_res.json()["anomaly_diffs"]}
    assert rev_changes["activity_drop"] == "removed"

    # Missing report returns 404
    assert client.get(f"/api/v1/reports/compare?a={id_01}&b=RPT-NOPE").status_code == 404
