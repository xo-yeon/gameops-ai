from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.ai import get_ai_settings, get_briefing_provider
from app.api.v1.datalab import get_datalab_client
from app.core.config import Settings
from app.db.base import get_db
from app.schemas.trends import (
    TrendBriefingRequest,
    TrendSnapshotResponse,
    TrendSourcesResponse,
)
from app.services.ai_provider import BriefingProvider
from app.services.ai_service import AiServiceError
from app.services.datalab_client import DataLabClient
from app.services.trend_service import TrendService

router = APIRouter(tags=["trends"])


@router.get("/trends/sources", response_model=TrendSourcesResponse)
def list_trend_sources_endpoint(
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> TrendSourcesResponse:
    return TrendService(db, cfg=cfg, datalab_client=datalab).list_sources()


@router.get("/trends/snapshot", response_model=TrendSnapshotResponse)
def get_trend_snapshot_endpoint(
    source_type: Literal["synthetic", "datalab"] = Query(default="synthetic"),
    source_id: str = Query(default="eval_activity_drop", min_length=1, max_length=128),
    days: int = Query(default=14, ge=1, le=31),
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> TrendSnapshotResponse:
    try:
        return TrendService(db, cfg=cfg, datalab_client=datalab).get_snapshot_with_cache(
            source_type=source_type, source_id=source_id, days=days
        )
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc


@router.post("/trends/briefing", response_model=TrendSnapshotResponse)
def generate_trend_briefing_endpoint(
    payload: TrendBriefingRequest,
    db: Session = Depends(get_db),
    cfg: Settings = Depends(get_ai_settings),
    provider: BriefingProvider | None = Depends(get_briefing_provider),
    datalab: DataLabClient = Depends(get_datalab_client),
) -> TrendSnapshotResponse:
    try:
        return TrendService(
            db, cfg=cfg, provider=provider, datalab_client=datalab
        ).generate_trend_briefing(
            source_type=payload.source_type,
            source_id=payload.source_id,
            days=payload.days,
        )
    except AiServiceError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
