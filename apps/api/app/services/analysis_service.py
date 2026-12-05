import json
from pydantic import TypeAdapter
from sqlalchemy.orm import Session

from app.core.config import settings
from app.domain.analyzer import analyze_observation, extract_cited_events
from app.domain.comparator import compare_reports
from app.domain.rewards import extract_reward_review_cases
from app.repositories.report_repository import ReportRepository
from app.schemas.observation import ObservationEvent, ObservationInput
from app.schemas.report import (
    AnalyzeResponse,
    ReportComparisonResponse,
    ReportSummaryItem,
    ReviewReport,
    TriageCreateRequest,
    TriageRecord,
)
from app.schemas.rewards import (
    RewardReviewCase,
    RewardVerdictCreateRequest,
    RewardVerdictRecord,
)

_EVENTS_ADAPTER = TypeAdapter(list[ObservationEvent])
_REWARD_CASES_ADAPTER = TypeAdapter(list[RewardReviewCase])


class CandidateNotFoundError(ValueError):
    pass


def _parse_cited_events(raw_json: str | None) -> list[ObservationEvent] | None:
    if raw_json is None:
        return None
    return _EVENTS_ADAPTER.validate_python(json.loads(raw_json))


class AnalysisService:
    def __init__(self, db: Session) -> None:
        self.repo = ReportRepository(db)

    def analyze_and_persist(self, obs: ObservationInput) -> AnalyzeResponse:
        report = analyze_observation(obs, engine_version=settings.engine_version)
        cited_events = extract_cited_events(obs, report)
        reward_cases = extract_reward_review_cases(obs, report)
        row, _created = self.repo.upsert_report(
            report, cited_events=cited_events, reward_cases=reward_cases
        )
        persisted_report = ReviewReport.model_validate_json(row.report_json)
        triage = self.repo.list_triage(row.report_id)
        return AnalyzeResponse(
            report=persisted_report,
            triage_records=triage,
            evidence_events=_parse_cited_events(row.cited_events_json),
            persisted=True,
        )

    def get_reward_cases(self, report_id: str) -> list[RewardReviewCase]:
        row = self.repo.get_report(report_id)
        if row is None or not row.reward_cases_json:
            return []
        cases = _REWARD_CASES_ADAPTER.validate_python(json.loads(row.reward_cases_json))
        verdicts = self.repo.list_reward_verdicts(report_id)
        by_case: dict[str, list[RewardVerdictRecord]] = {}
        for v in verdicts:
            by_case.setdefault(v.case_id, []).append(v)
        return [c.model_copy(update={"verdicts": by_case.get(c.case_id, [])}) for c in cases]

    def add_reward_verdict(
        self,
        *,
        report_id: str,
        case_id: str,
        payload: RewardVerdictCreateRequest,
    ) -> RewardVerdictRecord:
        return self.repo.add_reward_verdict(report_id, case_id, payload)

    def get_report(self, report_id: str) -> AnalyzeResponse | None:
        row = self.repo.get_report(report_id)
        if row is None:
            return None
        report = ReviewReport.model_validate_json(row.report_json)
        triage = self.repo.list_triage(row.report_id)
        return AnalyzeResponse(
            report=report,
            triage_records=triage,
            evidence_events=_parse_cited_events(row.cited_events_json),
            persisted=True,
        )

    def list_reports(
        self,
        *,
        status: str | None = None,
        q: str | None = None,
        limit: int = 50,
    ) -> list[ReportSummaryItem]:
        return self.repo.list_reports(status=status, q=q, limit=limit)

    def add_triage(
        self, report_id: str, payload: TriageCreateRequest
    ) -> TriageRecord | None:
        row = self.repo.get_report(report_id)
        if row is None:
            return None
        report = ReviewReport.model_validate_json(row.report_json)
        if not any(
            candidate.candidate_id == payload.candidate_id
            for candidate in report.anomaly_candidates
        ):
            raise CandidateNotFoundError(payload.candidate_id)
        return self.repo.add_triage(report_id, payload)

    def compare_reports(
        self, report_id_a: str, report_id_b: str
    ) -> tuple[ReportComparisonResponse | None, str | None]:
        row_a = self.repo.get_report(report_id_a)
        if row_a is None:
            return None, f"Report A '{report_id_a}' not found"
        row_b = self.repo.get_report(report_id_b)
        if row_b is None:
            return None, f"Report B '{report_id_b}' not found"
        rep_a = ReviewReport.model_validate_json(row_a.report_json)
        rep_b = ReviewReport.model_validate_json(row_b.report_json)
        return compare_reports(rep_a, rep_b), None
