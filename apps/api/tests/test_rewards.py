import json
from pathlib import Path
from fastapi.testclient import TestClient
from jsonschema import validate
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base, get_db
from app.db.models import TriageFeedbackRow
from app.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"
INPUT_SCHEMA = json.loads(
    (FOUNDATION_DIR / "schemas" / "observation_input.schema.json").read_text(
        encoding="utf-8"
    )
)
REPORT_SCHEMA = json.loads(
    (FOUNDATION_DIR / "schemas" / "review_report.schema.json").read_text(
        encoding="utf-8"
    )
)


def _make_client():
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
    return TestClient(app), TestingSessionLocal


def test_reward_fixture_05_schema_and_four_distinct_classifications() -> None:
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "05_reward_duplicate_cases.json").read_text(
            encoding="utf-8"
        )
    )
    validate(instance=raw, schema=INPUT_SCHEMA)

    client, SessionLocal = _make_client()
    seeded = client.post("/api/v1/rewards/seed-sample")
    assert seeded.status_code == 200
    body = seeded.json()
    assert body["report_id"] is not None
    cases = body["cases"]
    assert len(cases) == 4

    by_class = {c["suggested_classification"]: c for c in cases}
    assert set(by_class.keys()) == {
        "normal_grant",
        "log_duplicate_only",
        "actual_duplicate_grant",
        "insufficient_record",
    }

    # Verify each case has left/right tx comparison and timeline
    log_dup = by_class["log_duplicate_only"]
    assert log_dup["same_transaction_id"] is True
    assert log_dup["left_tx"]["balance_after"] == log_dup["right_tx"]["balance_after"]
    assert len(log_dup["timeline"]) >= 3

    actual_dup = by_class["actual_duplicate_grant"]
    assert actual_dup["same_transaction_id"] is False
    assert actual_dup["tick_gap_seconds"] == 12
    assert actual_dup["left_tx"]["balance_before"] == 1000
    assert actual_dup["left_tx"]["balance_after"] == 2000
    assert actual_dup["right_tx"]["balance_after"] == 3000

    normal = by_class["normal_grant"]
    assert normal["same_transaction_id"] is False
    assert normal["tick_gap_seconds"] > 3600

    insufficient = by_class["insufficient_record"]
    assert insufficient["same_transaction_id"] is False
    assert insufficient["left_tx"]["balance_before"] is None

    # Verify report matches review_report schema
    report_detail = client.get(f"/api/v1/reports/{body['report_id']}").json()
    validate(instance=report_detail["report"], schema=REPORT_SCHEMA)

    # Submit all 4 reward verdicts and check mapped_general_verdict + isolation from general triage
    expected_map = {
        "normal_grant": "false_positive",
        "log_duplicate_only": "ingestion_bug",
        "actual_duplicate_grant": "needs_investigation",
        "insufficient_record": "needs_investigation",
    }
    for classification, expected_general in expected_map.items():
        case = by_class[classification]
        res = client.post(
            f"/api/v1/rewards/cases/{case['case_id']}/verdict",
            json={
                "report_id": body["report_id"],
                "verdict": classification,
                "reviewer_label": "qa-ops",
                "note": f"verified {classification}",
            },
        )
        assert res.status_code == 201
        rec = res.json()
        assert rec["verdict"] == classification
        assert rec["mapped_general_verdict"] == expected_general

    # General triage list remains strictly typed and isolated from reward_duplicate scope
    reloaded_report = client.get(f"/api/v1/reports/{body['report_id']}").json()
    assert reloaded_report["triage_records"] == []

    # Reward cases reload includes saved verdicts
    reloaded_cases = client.get(
        f"/api/v1/rewards/cases?report_id={body['report_id']}"
    ).json()["cases"]
    assert all(len(c["verdicts"]) == 1 for c in reloaded_cases)

    # DB check: stored in triage_feedback with review_scope='reward_duplicate'
    with SessionLocal() as db:
        rows = db.scalars(select(TriageFeedbackRow)).all()
        assert len(rows) == 4
        assert all(r.review_scope == "reward_duplicate" for r in rows)


def test_reward_verdict_unknown_case_returns_404() -> None:
    client, _ = _make_client()
    body = client.post("/api/v1/rewards/seed-sample").json()
    res = client.post(
        "/api/v1/rewards/cases/RWD-UNKNOWN/verdict",
        json={
            "report_id": body["report_id"],
            "verdict": "normal_grant",
            "reviewer_label": "ops",
            "note": "",
        },
    )
    assert res.status_code == 404
