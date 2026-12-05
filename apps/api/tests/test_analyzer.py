import json
from pathlib import Path
import jsonschema
import pytest
from pydantic import ValidationError

from app.domain.analyzer import analyze_observation
from app.schemas.observation import ObservationInput

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"
INPUT_SCHEMA = json.loads(
    (FOUNDATION_DIR / "schemas" / "observation_input.schema.json").read_text(encoding="utf-8")
)
REPORT_SCHEMA = json.loads(
    (FOUNDATION_DIR / "schemas" / "review_report.schema.json").read_text(encoding="utf-8")
)


def _load_fixture(rel_path: str) -> ObservationInput:
    raw = json.loads((FOUNDATION_DIR / rel_path).read_text(encoding="utf-8"))
    jsonschema.validate(instance=raw, schema=INPUT_SCHEMA)
    return ObservationInput.model_validate(raw)


@pytest.mark.parametrize(
    "rel_path,expected_status",
    [
        ("fixtures/01_normal_baseline.json", "normal"),
        ("fixtures/02_activity_drop_supply_concentration.json", "review_needed"),
        ("fixtures/03_quality_edge_cases.json", "review_needed"),
        ("fixtures/04_insufficient_data.json", "insufficient_data"),
        ("example_input.json", "review_needed"),
    ],
)
def test_all_fixtures_match_json_schemas_and_expected_status(
    rel_path: str, expected_status: str
) -> None:
    obs = _load_fixture(rel_path)
    report = analyze_observation(obs)
    report_dict = report.model_dump(mode="json")

    jsonschema.validate(instance=report_dict, schema=REPORT_SCHEMA)
    assert report.status == expected_status

    input_event_ids = {e.event_id for e in obs.events}
    for cand in report.anomaly_candidates:
        assert all(eid in input_event_ids for eid in cand.evidence_event_ids)


def test_normal_baseline_has_no_anomalies_or_quality_issues() -> None:
    obs = _load_fixture("fixtures/01_normal_baseline.json")
    report = analyze_observation(obs)

    assert report.status == "normal"
    assert len(report.anomaly_candidates) == 0
    assert report.observation_window.completed_utc_days == 7
    assert report.observation_window.has_partial_day is False
    assert len(report.data_quality.transport_retry_duplicates) == 0
    assert len(report.data_quality.business_reward_duplicates) == 0
    assert len(report.data_quality.ledger_balance_mismatches) == 0


def test_activity_drop_concentration_and_patch_context() -> None:
    obs = _load_fixture("fixtures/02_activity_drop_supply_concentration.json")
    report = analyze_observation(obs)

    categories = {c.category for c in report.anomaly_candidates}
    assert "activity_drop" in categories
    assert "currency_supply_surge" in categories
    assert "supply_concentration" in categories
    assert "sink_ratio_drop" in categories

    drop_cand = next(c for c in report.anomaly_candidates if c.category == "activity_drop")
    assert any("v1.1.0" in ctx for ctx in drop_cand.temporal_context)
    assert len(drop_cand.evidence_event_ids) > 0


def test_quality_edge_cases_distinguish_retry_vs_business_dup_and_drift() -> None:
    obs = _load_fixture("fixtures/03_quality_edge_cases.json")
    report = analyze_observation(obs)

    assert report.observation_window.completed_utc_days == 6
    assert report.observation_window.has_partial_day is True
    assert report.daily_metrics[-1].is_partial is True

    assert len(report.data_quality.transport_retry_duplicates) == 1
    assert len(report.data_quality.business_reward_duplicates) == 1
    assert len(report.data_quality.ledger_balance_mismatches) == 1

    categories = {c.category for c in report.anomaly_candidates}
    assert "business_reward_duplicate" in categories
    assert "ledger_balance_mismatch" in categories


def test_reproducibility_produces_identical_report_id_and_hash() -> None:
    obs = _load_fixture("example_input.json")
    r1 = analyze_observation(obs, generated_at_utc="2026-12-05T00:00:00Z")
    r2 = analyze_observation(obs, generated_at_utc="2026-12-05T01:00:00Z")

    assert r1.report_id == r2.report_id
    assert r1.input_sha256 == r2.input_sha256


@pytest.mark.parametrize(
    "forbidden_field",
    ["evaluator_answers", "generator_seed", "api_keys", "patient_records"],
)
def test_forbidden_fields_are_rejected(forbidden_field: str) -> None:
    raw = json.loads(
        (FOUNDATION_DIR / "fixtures" / "04_insufficient_data.json").read_text(encoding="utf-8")
    )
    raw[forbidden_field] = "should-fail"
    with pytest.raises(ValidationError):
        ObservationInput.model_validate(raw)
