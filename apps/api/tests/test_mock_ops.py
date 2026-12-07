"""Tests for Subtask 1-3: Mock Ops API idempotency, 409 approval check, and retry behavior."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.api.v1.ai import get_ai_settings
from app.core.config import Settings
from app.db.base import Base, get_db
from app.db.models import MockOpsAppliedRow, OpsDraftRow, OpsRunRow
from app.main import create_app
from app.schemas.ops_runs import (
    OpsApplyRequest,
    OpsDecisionRequest,
    OpsRunCreateRequest,
)
from app.services.ai_provider import ProviderCallResult
from app.services.mock_ops_service import reset_mock_ops_failure_counters
from app.services.ops_run_service import OpsRunService
from tests.test_ops_graph import (
    SequenceFakeProvider,
    _base_request,
    _valid_docs_json,
    _valid_draft_json,
)


def _setup_mock_ops_client(tmp_path: Path, *, fail_first_n: int = 0):
    reset_mock_ops_failure_counters()
    tmp_path.mkdir(parents=True, exist_ok=True)
    db_path = tmp_path / "mock_ops.sqlite"
    graph_path = tmp_path / "graph.sqlite"
    engine = create_engine(
        f"sqlite:///{db_path}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        database_url=f"sqlite:///{db_path}",
        graph_checkpoint_path=str(graph_path),
        ai_enabled=True,
        ai_monthly_cap_krw=10000.0,
        anthropic_api_key=None,
        mockops_fail_first_n=fail_first_n,
    )
    app = create_app()

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_ai_settings] = lambda: cfg
    return TestClient(app), SessionLocal, cfg


def _seed_run(SessionLocal, run_id: str, status: str) -> None:
    req = _base_request()
    draft_payload = {
        "plan": {
            "background": "운영 검토용 기본 초안",
            "target_metric_id": "dau",
            "target_description": "{segment_label} 대상",
            "participation_condition": "접속 참여",
            "risks": ["확인 필요"],
            "success_check_plan": "{dau_latest} 추이 확인",
            "prelaunch_checklist": ["최종 확인"],
        },
        "config": _sample_config_payload(),
    }
    with SessionLocal() as db:
        db.add(
            OpsRunRow(
                run_id=run_id,
                kind="event_plan",
                status=status,
                request_json=req.model_dump_json(),
                source_type="synthetic",
                source_id="eval_activity_drop",
                snapshot_id="TRD-TEST",
                rewrite_count=0,
                created_at_utc="2026-12-07T00:00:00Z",
                updated_at_utc="2026-12-07T00:00:00Z",
            )
        )
        db.add(
            OpsDraftRow(
                run_id=run_id,
                version=1,
                author="ai",
                content_json=json.dumps(draft_payload, ensure_ascii=False),
                violations_json="[]",
                created_at_utc="2026-12-07T00:00:00Z",
            )
        )
        db.commit()


def _sample_config_payload() -> dict:
    return {
        "event_kind": "login_bonus",
        "segment": "all",
        "start_day": 20,
        "end_day": 26,
        "rewards": [{"item_id": "ITM-GEM", "qty_per_user": 150}],
        "reward_multiplier": 1.0,
    }


def test_mock_ops_requires_idempotency_key_and_approval(tmp_path: Path) -> None:
    client, SessionLocal, _cfg = _setup_mock_ops_client(tmp_path)
    _seed_run(SessionLocal, "RUN-UNAPPROVED", "awaiting_approval")

    # Missing Idempotency-Key -> 400
    r_missing = client.post(
        "/api/v1/mock-ops/events",
        json={"run_id": "RUN-UNAPPROVED", "config": _sample_config_payload()},
    )
    assert r_missing.status_code == 400

    # Unapproved run -> 409, zero DB rows
    r_unapproved = client.post(
        "/api/v1/mock-ops/events",
        headers={"Idempotency-Key": "ops-run-RUN-UNAPPROVED"},
        json={"run_id": "RUN-UNAPPROVED", "config": _sample_config_payload()},
    )
    assert r_unapproved.status_code == 409
    assert r_unapproved.json()["detail"]["code"] == "approval_required"
    assert client.get("/api/v1/mock-ops/events").json()["events"] == []


def test_mock_ops_idempotent_duplicate_post_and_list(tmp_path: Path) -> None:
    client, SessionLocal, _cfg = _setup_mock_ops_client(tmp_path)
    _seed_run(SessionLocal, "RUN-APPROVED-1", "approved")

    headers = {"Idempotency-Key": "ops-run-RUN-APPROVED-1"}
    body = {"run_id": "RUN-APPROVED-1", "config": _sample_config_payload()}

    r1 = client.post("/api/v1/mock-ops/events", headers=headers, json=body)
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["reused"] is False

    r2 = client.post("/api/v1/mock-ops/events", headers=headers, json=body)
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["reused"] is True
    assert d2["id"] == d1["id"]

    listed = client.get("/api/v1/mock-ops/events").json()["events"]
    assert len(listed) == 1
    assert listed[0]["run_id"] == "RUN-APPROVED-1"


def test_mock_ops_rejects_config_mismatch_and_different_key_already_applied(tmp_path: Path) -> None:
    client, SessionLocal, _cfg = _setup_mock_ops_client(tmp_path)
    _seed_run(SessionLocal, "RUN-APPROVED-GUARD", "approved")

    # 1. Approved run called with tampered config (SSR ticket x99) -> 409 config_mismatch, 0 rows
    tampered = _sample_config_payload()
    tampered["rewards"] = [{"item_id": "ITM-SSR-TICKET", "qty_per_user": 99}]
    r_mismatch = client.post(
        "/api/v1/mock-ops/events",
        headers={"Idempotency-Key": "tampered-key"},
        json={"run_id": "RUN-APPROVED-GUARD", "config": tampered},
    )
    assert r_mismatch.status_code == 409
    assert r_mismatch.json()["detail"]["code"] == "config_mismatch"
    assert client.get("/api/v1/mock-ops/events").json()["events"] == []

    # 2. First legitimate apply succeeds -> 1 row
    r_ok = client.post(
        "/api/v1/mock-ops/events",
        headers={"Idempotency-Key": "key-first"},
        json={"run_id": "RUN-APPROVED-GUARD", "config": _sample_config_payload()},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["reused"] is False

    # 3. Same config with DIFFERENT Idempotency-Key -> 409 already_applied, still 1 row
    r_dup_key = client.post(
        "/api/v1/mock-ops/events",
        headers={"Idempotency-Key": "key-second-different"},
        json={"run_id": "RUN-APPROVED-GUARD", "config": _sample_config_payload()},
    )
    assert r_dup_key.status_code == 409
    assert r_dup_key.json()["detail"]["code"] == "already_applied"
    assert len(client.get("/api/v1/mock-ops/events").json()["events"]) == 1

    # 4. Same config with SAME Idempotency-Key -> idempotent 200 reused=True
    r_same = client.post(
        "/api/v1/mock-ops/events",
        headers={"Idempotency-Key": "key-first"},
        json={"run_id": "RUN-APPROVED-GUARD", "config": _sample_config_payload()},
    )
    assert r_same.status_code == 200
    assert r_same.json()["reused"] is True
    assert len(client.get("/api/v1/mock-ops/events").json()["events"]) == 1


def test_apply_retries_succeed_on_fail_first_1_and_fail_on_fail_first_3(tmp_path: Path) -> None:
    # 1. FAIL_FIRST_N=1 -> succeeds on 2nd attempt
    _c1, Session1, cfg1 = _setup_mock_ops_client(tmp_path / "f1", fail_first_n=1)
    provider1 = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1000, 300),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 900, 300),
        ]
    )
    with Session1() as db:
        svc = OpsRunService(db, cfg=cfg1, provider=provider1)
        run = svc.create_run(_base_request())
        svc.submit_decision(run.run_id, OpsDecisionRequest(action="approve", actor_label="ops"))
        applied = svc.apply_run(run.run_id, OpsApplyRequest(actor_label="ops"))
        assert applied.status == "applied"
        assert applied.apply_result is not None
        assert applied.apply_result.attempts == 2
        assert len(db.scalars(select(MockOpsAppliedRow)).all()) == 1

    # 2. FAIL_FIRST_N=3 -> exhausts 3 attempts (initial + 2 retries) -> apply_failed
    _c2, Session2, cfg2 = _setup_mock_ops_client(tmp_path / "f3", fail_first_n=3)
    provider2 = SequenceFakeProvider(
        [
            lambda _s, _u: ProviderCallResult("end_turn", _valid_draft_json(), 1000, 300),
            lambda _s, _u: ProviderCallResult("end_turn", _valid_docs_json(), 900, 300),
        ]
    )
    with Session2() as db:
        svc = OpsRunService(db, cfg=cfg2, provider=provider2)
        run = svc.create_run(_base_request())
        svc.submit_decision(run.run_id, OpsDecisionRequest(action="approve", actor_label="ops"))
        failed = svc.apply_run(run.run_id, OpsApplyRequest(actor_label="ops"))
        assert failed.status == "apply_failed"
        assert failed.apply_result is not None
        assert failed.apply_result.attempts == 3
        assert len(db.scalars(select(MockOpsAppliedRow)).all()) == 0
