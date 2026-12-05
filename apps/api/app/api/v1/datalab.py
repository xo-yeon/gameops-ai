from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.base import get_db
from app.schemas.datalab import (
    DataLabAnalyzeRequest,
    DataLabStatusResponse,
    DataLabWorldsResponse,
)
from app.schemas.report import AnalyzeResponse
from app.services.analysis_service import AnalysisService
from app.services.datalab_client import DataLabClient, DataLabClientError

router = APIRouter(prefix="/datalab", tags=["datalab"])


def get_datalab_client() -> DataLabClient:
    return DataLabClient(cfg=settings)


@router.get("/status", response_model=DataLabStatusResponse)
def get_datalab_status_endpoint(
    client: DataLabClient = Depends(get_datalab_client),
) -> DataLabStatusResponse:
    return client.get_status()


@router.get("/worlds", response_model=DataLabWorldsResponse)
def list_datalab_worlds_endpoint(
    client: DataLabClient = Depends(get_datalab_client),
) -> DataLabWorldsResponse:
    try:
        worlds = client.list_worlds()
    except DataLabClientError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc
    return DataLabWorldsResponse(worlds=worlds)


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_datalab_world_endpoint(
    payload: DataLabAnalyzeRequest,
    db: Session = Depends(get_db),
    client: DataLabClient = Depends(get_datalab_client),
) -> AnalyzeResponse:
    try:
        target = next(
            (world for world in client.list_worlds() if world.world_id == payload.world_id),
            None,
        )
        if target is None:
            raise DataLabClientError(
                404,
                "world_not_found",
                f"world '{payload.world_id}'를 찾을 수 없습니다.",
            )
        to_day = payload.to_day if payload.to_day is not None else target.next_day_index - 1
        from_day = (
            payload.from_day
            if payload.from_day is not None
            else max(0, to_day - payload.default_days + 1)
        )
        obs = client.fetch_observations(world=target, from_day=from_day, to_day=to_day)
    except DataLabClientError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message},
        ) from exc

    return AnalysisService(db).analyze_and_persist(obs)
