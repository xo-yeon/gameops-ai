"""In-process Mock Ops server logic with idempotency key, approval check, and 503 fault injection."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, settings as default_settings
from app.db.models import MockOpsAppliedRow, OpsDraftRow, OpsRunRow
from app.domain.ops_policy import OpsEventConfig, ScheduledEventRef
from app.schemas.ops_runs import (
    MockOpsEventListResponse,
    MockOpsEventRecord,
    OpsDraftContent,
)


class MockOpsError(RuntimeError):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


class MockOpsTransientError(MockOpsError):
    """503 Service Unavailable raised for retry testing (GAMEOPS_MOCKOPS_FAIL_FIRST_N)."""

    def __init__(self, message: str = "Mock Ops server temporarily unavailable (simulated 503)") -> None:
        super().__init__(503, "mock_ops_unavailable", message)


# Process-wide attempt counter per idempotency key for deterministic FAIL_FIRST_N testing
_FAIL_COUNTER_LOCK = threading.Lock()
_ATTEMPTS_BY_KEY: dict[str, int] = {}


def reset_mock_ops_failure_counters() -> None:
    with _FAIL_COUNTER_LOCK:
        _ATTEMPTS_BY_KEY.clear()


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class MockOpsService:
    def __init__(self, db: Session, *, cfg: Settings | None = None) -> None:
        self.db = db
        self.cfg = cfg or default_settings

    def list_applied_events(self) -> MockOpsEventListResponse:
        rows = self.db.scalars(
            select(MockOpsAppliedRow).order_by(desc(MockOpsAppliedRow.id))
        ).all()
        return MockOpsEventListResponse(
            events=[self._to_record(r, reused=False) for r in rows]
        )

    def list_scheduled_event_refs(self) -> list[ScheduledEventRef]:
        rows = self.db.scalars(
            select(MockOpsAppliedRow).order_by(MockOpsAppliedRow.id.asc())
        ).all()
        refs: list[ScheduledEventRef] = []
        for r in rows:
            cfg = OpsEventConfig.model_validate(json.loads(r.config_json))
            refs.append(
                ScheduledEventRef(
                    event_id=f"MOCK-{r.id}",
                    event_kind=cfg.event_kind,
                    title=f"Applied {cfg.event_kind} ({r.run_id})",
                    start_day=cfg.start_day,
                    end_day=cfg.end_day,
                )
            )
        return refs

    def apply_event(
        self,
        *,
        idempotency_key: str,
        run_id: str,
        config: OpsEventConfig,
        fail_first_n_override: int | None = None,
    ) -> MockOpsEventRecord:
        key = idempotency_key.strip()
        if not key:
            raise MockOpsError(400, "missing_idempotency_key", "Idempotency-Key 헤더가 필요합니다.")

        # 1. Server-side approval verification (never trust client button state alone)
        run = self.db.get(OpsRunRow, run_id)
        if run is None:
            raise MockOpsError(404, "run_not_found", f"실행 '{run_id}'을(를) 찾을 수 없습니다.")

        # 2. Verify payload config strictly matches the latest draft config of this run
        latest_draft_row = self.db.scalars(
            select(OpsDraftRow)
            .where(OpsDraftRow.run_id == run_id)
            .order_by(desc(OpsDraftRow.version))
            .limit(1)
        ).first()
        if latest_draft_row is None:
            raise MockOpsError(
                409,
                "config_mismatch",
                f"실행 '{run_id}'에 승인 가능한 초안 설정이 없어 모의 반영할 수 없습니다.",
            )
        latest_draft = OpsDraftContent.model_validate(json.loads(latest_draft_row.content_json))
        if latest_draft.config.model_dump() != config.model_dump():
            raise MockOpsError(
                409,
                "config_mismatch",
                "요청 본문의 운영 설정(config)이 해당 실행의 최신 승인 초안 설정과 일치하지 않습니다.",
            )

        # 3. Idempotent replay check for the same Idempotency-Key
        existing = self.db.scalars(
            select(MockOpsAppliedRow).where(MockOpsAppliedRow.idempotency_key == key)
        ).first()
        if existing is not None:
            if existing.run_id != run_id:
                raise MockOpsError(
                    409,
                    "idempotency_key_conflict",
                    f"Idempotency-Key '{key}'가 다른 실행('{existing.run_id}')에 이미 사용되었습니다.",
                )
            return self._to_record(existing, reused=True)

        # 4. At most one applied record per run_id (reject different key for already-applied run)
        existing_for_run = self.db.scalars(
            select(MockOpsAppliedRow).where(MockOpsAppliedRow.run_id == run_id).limit(1)
        ).first()
        if existing_for_run is not None:
            raise MockOpsError(
                409,
                "already_applied",
                f"실행 '{run_id}'은(는) 이미 반영 완료되어(키: {existing_for_run.idempotency_key}) 다른 키로 중복 반영할 수 없습니다.",
            )

        if run.status not in ("approved", "applying"):
            raise MockOpsError(
                409,
                "approval_required",
                f"승인된 실행만 모의 운영 API에 반영할 수 있습니다(현재 상태: {run.status}).",
            )

        # 2. Optional deterministic transient 503 injection for retry testing
        fail_first_n = (
            fail_first_n_override
            if fail_first_n_override is not None
            else self.cfg.mockops_fail_first_n
        )
        if fail_first_n > 0:
            with _FAIL_COUNTER_LOCK:
                seen = _ATTEMPTS_BY_KEY.get(key, 0) + 1
                _ATTEMPTS_BY_KEY[key] = seen
            if seen <= fail_first_n:
                raise MockOpsTransientError(
                    f"모의 운영 서버 일시 오류 503 (시도 {seen}/{fail_first_n})"
                )

        # 3. Persist applied event with unique idempotency_key
        row = MockOpsAppliedRow(
            idempotency_key=key,
            run_id=run_id,
            config_json=config.model_dump_json(),
            applied_at_utc=_utc_now(),
        )
        self.db.add(row)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.scalars(
                select(MockOpsAppliedRow).where(MockOpsAppliedRow.idempotency_key == key)
            ).first()
            if existing is None:
                raise
            return self._to_record(existing, reused=True)
        self.db.refresh(row)
        return self._to_record(row, reused=False)

    @staticmethod
    def _to_record(row: MockOpsAppliedRow, *, reused: bool) -> MockOpsEventRecord:
        return MockOpsEventRecord(
            id=row.id,
            idempotency_key=row.idempotency_key,
            run_id=row.run_id,
            config=OpsEventConfig.model_validate(json.loads(row.config_json)),
            applied_at_utc=row.applied_at_utc,
            reused=reused,
        )
