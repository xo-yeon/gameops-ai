from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.schemas.observation import ObservationInput
from app.schemas.report import (
    AnalyzeResponse,
    ReportComparisonResponse,
    ReportSummaryItem,
    TriageCreateRequest,
    TriageRecord,
)
from app.services.analysis_service import AnalysisService, CandidateNotFoundError

router = APIRouter(prefix="/reports", tags=["reports"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_observation_endpoint(
    payload: ObservationInput,
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    return AnalysisService(db).analyze_and_persist(payload)


@router.get("", response_model=list[ReportSummaryItem])
def list_reports_endpoint(
    status: Literal["normal", "review_needed", "insufficient_data"] | None = Query(
        default=None
    ),
    q: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[ReportSummaryItem]:
    return AnalysisService(db).list_reports(status=status, q=q, limit=limit)


@router.get("/compare", response_model=ReportComparisonResponse)
def compare_reports_endpoint(
    a: str = Query(..., min_length=1, max_length=64),
    b: str = Query(..., min_length=1, max_length=64),
    db: Session = Depends(get_db),
) -> ReportComparisonResponse:
    result, err = AnalysisService(db).compare_reports(a, b)
    if result is None:
        raise HTTPException(status_code=404, detail=err or "Report not found")
    return result


@router.get("/{report_id}", response_model=AnalyzeResponse)
def get_report_endpoint(
    report_id: str,
    db: Session = Depends(get_db),
) -> AnalyzeResponse:
    res = AnalysisService(db).get_report(report_id)
    if res is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found")
    return res


@router.post("/{report_id}/triage", response_model=TriageRecord, status_code=201)
def create_triage_endpoint(
    report_id: str,
    payload: TriageCreateRequest,
    db: Session = Depends(get_db),
) -> TriageRecord:
    try:
        record = AnalysisService(db).add_triage(report_id, payload)
    except CandidateNotFoundError as exc:
        raise HTTPException(
            status_code=404, detail="Candidate not found in this report"
        ) from exc
    if record is None:
        raise HTTPException(status_code=404, detail=f"Report '{report_id}' not found")
    return record
