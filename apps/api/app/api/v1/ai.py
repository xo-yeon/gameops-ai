from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import Settings, settings
from app.db.base import get_db
from app.schemas.ai import AiStatusResponse, AiUsageResponse, BriefingResponse
from app.services.ai_provider import BriefingProvider
from app.services.ai_service import AiBriefingService, AiServiceError

router = APIRouter(tags=["ai-briefing"])


def get_ai_settings() -> Settings:
    return settings


def get_briefing_provider() -> BriefingProvider | None:
    return None


@router.get("/ai/status", response_model=AiStatusResponse)
def get_ai_status_endpoint(
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
) -> AiStatusResponse:
    return AiBriefingService(db, cfg=cfg, provider=provider).get_status()


@router.get("/ai/usage", response_model=AiUsageResponse)
def get_ai_usage_endpoint(
    utc_month: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
) -> AiUsageResponse:
    return AiBriefingService(db, cfg=cfg, provider=provider).get_usage(
        utc_month=utc_month, limit=limit
    )


@router.get("/reports/{report_id}/briefing", response_model=BriefingResponse)
def get_report_briefing_endpoint(
    report_id: str,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
) -> BriefingResponse:
    try:
        return AiBriefingService(db, cfg=cfg, provider=provider).get_briefing(report_id)
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/reports/{report_id}/briefing", response_model=BriefingResponse)
def generate_report_briefing_endpoint(
    report_id: str,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
) -> BriefingResponse:
    try:
        return AiBriefingService(db, cfg=cfg, provider=provider).generate_briefing(
            report_id
        )
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
