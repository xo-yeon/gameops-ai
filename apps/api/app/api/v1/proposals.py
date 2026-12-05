from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.api.v1.datalab import get_datalab_client
from app.core.config import Settings
from app.db.base import get_db
from app.schemas.proposals import (
    ProposalContextResponse,
    ProposalDecisionCreateRequest,
    ProposalDecisionRecord,
    ProposalGenerateRequest,
)
from app.services.ai_provider import BriefingProvider
from app.services.ai_service import AiServiceError
from app.services.datalab_client import DataLabClient
from app.services.proposal_service import ProposalService

router = APIRouter(tags=["proposals"])


@router.get("/proposals/context", response_model=ProposalContextResponse)
def get_proposal_context_endpoint(
    source_type: Literal["synthetic", "datalab"] = Query(default="synthetic"),
    source_id: str = Query(default="eval_activity_drop", min_length=1, max_length=128),
    days: int = Query(default=14, ge=1, le=31),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> ProposalContextResponse:
    try:
        return ProposalService(db, cfg=cfg, datalab_client=datalab).get_context(
            source_type=source_type, source_id=source_id, days=days
        )
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/proposals/generate", response_model=ProposalContextResponse)
def generate_proposals_endpoint(
    payload: ProposalGenerateRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> ProposalContextResponse:
    try:
        return ProposalService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).generate_proposals(
            source_type=payload.source_type,
            source_id=payload.source_id,
            days=payload.days,
        )
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post(
    "/proposals/decisions",
    response_model=ProposalDecisionRecord,
    status_code=201,
)
def record_proposal_decision_endpoint(
    payload: ProposalDecisionCreateRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
) -> ProposalDecisionRecord:
    try:
        return ProposalService(db, cfg=cfg).record_decision(payload)
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
