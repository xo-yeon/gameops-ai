from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.base import get_db
from app.schemas.observation import ObservationInput
from app.schemas.rewards import (
    RewardCasesResponse,
    RewardVerdictCreateRequest,
    RewardVerdictRecord,
)
from app.services.analysis_service import AnalysisService
from app.services.fixture_service import FixtureService

router = APIRouter(tags=["rewards"])

VERDICT_MAPPING_NOTE = (
    "보상 중복 검토 판정은 기존 일반 검토 기록과 호환 매핑되어 함께 저장됩니다: "
    "정상 지급 → 오탐/정상(false_positive), 로그만 중복 → 수집 버그(ingestion_bug), "
    "실제 중복 지급·기록 부족 → 추가 조사 필요(needs_investigation)."
)


@router.get("/rewards/cases", response_model=RewardCasesResponse)
def list_reward_cases_endpoint(
    report_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> RewardCasesResponse:
    service = AnalysisService(db)
    target_id = report_id
    if not target_id:
        reports = service.list_reports(limit=20)
        # Prefer a report that already has reward review cases
        for item in reports:
            cases = service.get_reward_cases(item.report_id)
            if cases:
                return RewardCasesResponse(
                    report_id=item.report_id,
                    dataset_label=item.dataset_label,
                    verdict_mapping_note=VERDICT_MAPPING_NOTE,
                    cases=cases,
                )
        if not reports:
            return RewardCasesResponse(
                report_id=None,
                dataset_label=None,
                verdict_mapping_note=VERDICT_MAPPING_NOTE,
                cases=[],
            )
        target_id = reports[0].report_id

    detail = service.get_report(target_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Report '{target_id}' not found")
    cases = service.get_reward_cases(target_id)
    return RewardCasesResponse(
        report_id=detail.report.report_id,
        dataset_label=detail.report.dataset_label,
        verdict_mapping_note=VERDICT_MAPPING_NOTE,
        cases=cases,
    )


@router.post("/rewards/seed-sample", response_model=RewardCasesResponse)
def seed_reward_sample_endpoint(
    db: Session = Depends(get_db),
) -> RewardCasesResponse:
    obs = FixtureService().get_fixture("05_reward_duplicate_cases")
    if obs is None:
        raise HTTPException(
            status_code=404, detail="Reward duplicate sample fixture not found"
        )
    service = AnalysisService(db)
    analyzed = service.analyze_and_persist(obs)
    cases = service.get_reward_cases(analyzed.report.report_id)
    return RewardCasesResponse(
        report_id=analyzed.report.report_id,
        dataset_label=analyzed.report.dataset_label,
        verdict_mapping_note=VERDICT_MAPPING_NOTE,
        cases=cases,
    )


@router.post(
    "/rewards/cases/{case_id}/verdict",
    response_model=RewardVerdictRecord,
    status_code=201,
)
def submit_reward_verdict_endpoint(
    case_id: str,
    payload: RewardVerdictCreateRequest,
    db: Session = Depends(get_db),
) -> RewardVerdictRecord:
    service = AnalysisService(db)
    detail = service.get_report(payload.report_id)
    if detail is None:
        raise HTTPException(
            status_code=404, detail=f"Report '{payload.report_id}' not found"
        )
    cases = service.get_reward_cases(payload.report_id)
    if not any(c.case_id == case_id for c in cases):
        raise HTTPException(
            status_code=404,
            detail=f"Reward case '{case_id}' not found in report '{payload.report_id}'",
        )
    return service.add_reward_verdict(
        report_id=payload.report_id,
        case_id=case_id,
        payload=payload,
    )
