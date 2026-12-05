import json
from datetime import datetime, timezone
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import ReviewReportRow, TriageFeedbackRow
from app.schemas.observation import ObservationEvent
from app.schemas.report import (
    ReportSummaryItem,
    ReviewReport,
    TriageCreateRequest,
    TriageRecord,
)
from app.schemas.rewards import (
    REWARD_TO_GENERAL_VERDICT,
    RewardReviewCase,
    RewardVerdictCreateRequest,
    RewardVerdictRecord,
)


class ReportRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def upsert_report(
        self,
        report: ReviewReport,
        cited_events: list[ObservationEvent] | None = None,
        reward_cases: list[RewardReviewCase] | None = None,
    ) -> tuple[ReviewReportRow, bool]:
        cited_json = (
            json.dumps(
                [ev.model_dump(mode="json") for ev in cited_events],
                ensure_ascii=False,
            )
            if cited_events is not None
            else None
        )
        reward_json = (
            json.dumps(
                [c.model_dump(mode="json") for c in reward_cases],
                ensure_ascii=False,
            )
            if reward_cases is not None
            else None
        )
        existing = self.db.get(ReviewReportRow, report.report_id)
        if existing is not None:
            dirty = False
            if cited_json is not None and existing.cited_events_json != cited_json:
                existing.cited_events_json = cited_json
                dirty = True
            if reward_json is not None and existing.reward_cases_json != reward_json:
                existing.reward_cases_json = reward_json
                dirty = True
            if dirty:
                self.db.commit()
                self.db.refresh(existing)
            return existing, False

        row = ReviewReportRow(
            report_id=report.report_id,
            input_sha256=report.input_sha256,
            engine_version=report.engine_version,
            input_source=report.input_source,
            dataset_label=report.dataset_label,
            status=report.status,
            anomaly_count=len(report.anomaly_candidates),
            generated_at_utc=report.generated_at_utc,
            report_json=report.model_dump_json(),
            cited_events_json=cited_json,
            reward_cases_json=reward_json,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row, True

    def get_report(self, report_id: str) -> ReviewReportRow | None:
        return self.db.get(ReviewReportRow, report_id)

    def list_reports(
        self,
        *,
        status: str | None = None,
        q: str | None = None,
        limit: int = 50,
    ) -> list[ReportSummaryItem]:
        stmt = (
            select(
                ReviewReportRow,
                func.count(TriageFeedbackRow.id).label("triage_count"),
            )
            .outerjoin(
                TriageFeedbackRow,
                TriageFeedbackRow.report_id == ReviewReportRow.report_id,
            )
        )
        if status:
            stmt = stmt.where(ReviewReportRow.status == status)
        if q and q.strip():
            pattern = f"%{q.strip()}%"
            stmt = stmt.where(
                or_(
                    ReviewReportRow.dataset_label.ilike(pattern),
                    ReviewReportRow.report_id.ilike(pattern),
                )
            )
        stmt = (
            stmt.group_by(ReviewReportRow.report_id)
            .order_by(desc(ReviewReportRow.generated_at_utc))
            .limit(limit)
        )
        rows = self.db.execute(stmt).all()
        return [
            ReportSummaryItem(
                report_id=row.report_id,
                dataset_label=row.dataset_label,
                input_source=row.input_source,
                status=row.status,  # type: ignore[arg-type]
                engine_version=row.engine_version,
                input_sha256=row.input_sha256,
                anomaly_count=row.anomaly_count,
                triage_count=int(triage_count),
                generated_at_utc=row.generated_at_utc,
            )
            for row, triage_count in rows
        ]

    def list_triage(self, report_id: str) -> list[TriageRecord]:
        stmt = (
            select(TriageFeedbackRow)
            .where(
                TriageFeedbackRow.report_id == report_id,
                TriageFeedbackRow.review_scope == "general",
            )
            .order_by(desc(TriageFeedbackRow.id))
        )
        rows = self.db.scalars(stmt).all()
        return [
            TriageRecord(
                id=r.id,
                report_id=r.report_id,
                candidate_id=r.candidate_id,
                verdict=r.verdict,  # type: ignore[arg-type]
                reviewer_label=r.reviewer_label,
                note=r.note,
                created_at_utc=r.created_at_utc,
            )
            for r in rows
        ]

    def add_triage(
        self, report_id: str, payload: TriageCreateRequest
    ) -> TriageRecord | None:
        if self.db.get(ReviewReportRow, report_id) is None:
            return None
        row = TriageFeedbackRow(
            report_id=report_id,
            candidate_id=payload.candidate_id,
            review_scope="general",
            verdict=payload.verdict,
            mapped_general_verdict=payload.verdict,
            reviewer_label=payload.reviewer_label,
            note=payload.note,
            created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return TriageRecord(
            id=row.id,
            report_id=row.report_id,
            candidate_id=row.candidate_id,
            verdict=row.verdict,  # type: ignore[arg-type]
            reviewer_label=row.reviewer_label,
            note=row.note,
            created_at_utc=row.created_at_utc,
        )

    def list_reward_verdicts(self, report_id: str) -> list[RewardVerdictRecord]:
        stmt = (
            select(TriageFeedbackRow)
            .where(
                TriageFeedbackRow.report_id == report_id,
                TriageFeedbackRow.review_scope == "reward_duplicate",
            )
            .order_by(desc(TriageFeedbackRow.id))
        )
        rows = self.db.scalars(stmt).all()
        return [
            RewardVerdictRecord(
                id=r.id,
                report_id=r.report_id,
                case_id=r.candidate_id,
                verdict=r.verdict,  # type: ignore[arg-type]
                mapped_general_verdict=r.mapped_general_verdict
                or REWARD_TO_GENERAL_VERDICT.get(r.verdict, "needs_investigation"),  # type: ignore[arg-type]
                reviewer_label=r.reviewer_label,
                note=r.note,
                created_at_utc=r.created_at_utc,
            )
            for r in rows
        ]

    def add_reward_verdict(
        self, report_id: str, case_id: str, payload: RewardVerdictCreateRequest
    ) -> RewardVerdictRecord:
        mapped = REWARD_TO_GENERAL_VERDICT[payload.verdict]
        row = TriageFeedbackRow(
            report_id=report_id,
            candidate_id=case_id,
            review_scope="reward_duplicate",
            verdict=payload.verdict,
            mapped_general_verdict=mapped,
            reviewer_label=payload.reviewer_label,
            note=payload.note,
            created_at_utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return RewardVerdictRecord(
            id=row.id,
            report_id=row.report_id,
            case_id=row.candidate_id,
            verdict=row.verdict,  # type: ignore[arg-type]
            mapped_general_verdict=mapped,
            reviewer_label=row.reviewer_label,
            note=row.note,
            created_at_utc=row.created_at_utc,
        )
