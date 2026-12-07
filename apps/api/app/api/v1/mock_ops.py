"""Mock Ops REST API v1 endpoints (idempotency key, approval check, and applied event listing)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.ai import get_ai_settings
from app.core.config import Settings
from app.db.base import get_db
from app.schemas.ops_runs import (
    MockOpsApplyEventRequest,
    MockOpsEventListResponse,
    MockOpsEventRecord,
)
from app.services.mock_ops_service import MockOpsError, MockOpsService

router = APIRouter(tags=["mock-ops"])


@router.get("/mock-ops/events", response_model=MockOpsEventListResponse)
def list_mock_ops_events_endpoint(
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
) -> MockOpsEventListResponse:
    return MockOpsService(db, cfg=cfg).list_applied_events()


@router.post("/mock-ops/events", response_model=MockOpsEventRecord)
def apply_mock_ops_event_endpoint(
    payload: MockOpsApplyEventRequest,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
) -> MockOpsEventRecord:
    if not idempotency_key or not idempotency_key.strip():
        raise HTTPException(
            status_code=400,
            detail={
                "code": "missing_idempotency_key",
                "message": "Idempotency-Key 헤더가 필수입니다.",
            },
        )
    try:
        return MockOpsService(db, cfg=cfg).apply_event(
            idempotency_key=idempotency_key,
            run_id=payload.run_id,
            config=payload.config,
        )
    except MockOpsError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
