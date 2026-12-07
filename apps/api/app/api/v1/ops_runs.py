"""Stage 1 Ops Runs REST API v1 endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.api.v1.datalab import get_datalab_client
from app.core.config import Settings
from app.db.base import get_db
from app.domain.ops_policy import OpsPolicy, load_ops_policy
from app.schemas.ops_runs import (
    OpsApplyRequest,
    OpsDecisionRequest,
    OpsDraftSaveRequest,
    OpsRunCreateRequest,
    OpsRunDetailResponse,
    OpsRunListResponse,
    OpsSimulateRequest,
    OpsSimulateResponse,
)
from app.services.ai_provider import BriefingProvider
from app.services.ai_service import AiServiceError
from app.services.datalab_client import DataLabClient
from app.services.ops_run_service import OpsRunService

router = APIRouter(tags=["ops-runs"])


def _raise_http(exc: AiServiceError) -> None:
    raise HTTPException(
        status_code=exc.status_code,
        detail={"code": exc.code, "message": exc.message},
    ) from exc


@router.get("/ops-runs/policy", response_model=OpsPolicy)
def get_ops_policy_endpoint(
    cfg: Settings = Depends(get_ai_settings),
) -> OpsPolicy:
    return load_ops_policy(cfg.foundation_dir / "ops_policy.json")


@router.post("/ops-runs", response_model=OpsRunDetailResponse, status_code=201)
def create_ops_run_endpoint(
    payload: OpsRunCreateRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunDetailResponse:
    try:
        return OpsRunService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).create_run(payload)
    except AiServiceError as exc:
        _raise_http(exc)


@router.get("/ops-runs", response_model=OpsRunListResponse)
def list_ops_runs_endpoint(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunListResponse:
    return OpsRunService(db, cfg=cfg, datalab_client=datalab).list_runs(limit=limit)


@router.get("/ops-runs/{run_id}", response_model=OpsRunDetailResponse)
def get_ops_run_detail_endpoint(
    run_id: str,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunDetailResponse:
    try:
        return OpsRunService(db, cfg=cfg, datalab_client=datalab).get_run_detail(run_id)
    except AiServiceError as exc:
        _raise_http(exc)


@router.post("/ops-runs/{run_id}/drafts", response_model=OpsRunDetailResponse)
def save_ops_run_draft_endpoint(
    run_id: str,
    payload: OpsDraftSaveRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunDetailResponse:
    try:
        return OpsRunService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).save_human_draft(run_id, payload)
    except AiServiceError as exc:
        _raise_http(exc)


@router.post("/ops-runs/{run_id}/simulate", response_model=OpsSimulateResponse)
def simulate_ops_run_rewards_endpoint(
    run_id: str,
    payload: OpsSimulateRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsSimulateResponse:
    try:
        return OpsRunService(db, cfg=cfg, datalab_client=datalab).simulate_rewards(
            run_id, payload
        )
    except AiServiceError as exc:
        _raise_http(exc)


@router.post("/ops-runs/{run_id}/decision", response_model=OpsRunDetailResponse)
def decide_ops_run_endpoint(
    run_id: str,
    payload: OpsDecisionRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunDetailResponse:
    try:
        return OpsRunService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).submit_decision(run_id, payload)
    except AiServiceError as exc:
        _raise_http(exc)


@router.post("/ops-runs/{run_id}/apply", response_model=OpsRunDetailResponse)
def apply_ops_run_endpoint(
    run_id: str,
    payload: OpsApplyRequest = OpsApplyRequest(),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> OpsRunDetailResponse:
    try:
        return OpsRunService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).apply_run(run_id, payload)
    except AiServiceError as exc:
        _raise_http(exc)


@router.get("/ops-runs/{run_id}/export")
def export_ops_run_document_endpoint(
    run_id: str,
    doc: Literal["notice", "plan"] = Query(default="plan"),
    actor_label: str = Query(default="liveops-lead", min_length=1, max_length=64),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> PlainTextResponse:
    try:
        filename, markdown = OpsRunService(
            db, cfg=cfg, datalab_client=datalab
        ).export_document(run_id, doc=doc, actor_label=actor_label)
    except AiServiceError as exc:
        _raise_http(exc)
    return PlainTextResponse(
        content=markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
