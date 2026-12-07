from sqlalchemy import Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ReviewReportRow(Base):
    __tablename__ = "review_reports"

    report_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    input_sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    engine_version: Mapped[str] = mapped_column(String(64), nullable=False)
    input_source: Mapped[str] = mapped_column(String(32), nullable=False)
    dataset_label: Mapped[str | None] = mapped_column(String(160), nullable=True)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    anomaly_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    generated_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
    report_json: Mapped[str] = mapped_column(Text, nullable=False)
    cited_events_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    reward_cases_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    triage_records: Mapped[list["TriageFeedbackRow"]] = relationship(
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="TriageFeedbackRow.id.desc()",
    )


class TriageFeedbackRow(Base):
    __tablename__ = "triage_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("review_reports.report_id", ondelete="CASCADE"), index=True, nullable=False
    )
    candidate_id: Mapped[str] = mapped_column(String(64), nullable=False)
    review_scope: Mapped[str] = mapped_column(
        String(32), nullable=False, default="general", server_default="general"
    )
    verdict: Mapped[str] = mapped_column(String(32), nullable=False)
    mapped_general_verdict: Mapped[str | None] = mapped_column(String(32), nullable=True)
    reviewer_label: Mapped[str] = mapped_column(String(64), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)

    report: Mapped[ReviewReportRow] = relationship(back_populates="triage_records")


class AiCallLedgerRow(Base):
    __tablename__ = "ai_call_ledger"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    called_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
    utc_month: Mapped[str] = mapped_column(String(7), index=True, nullable=False)
    feature_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="report_briefing", server_default="report_briefing"
    )
    target_id: Mapped[str | None] = mapped_column(String(128), index=True, nullable=True)
    report_id: Mapped[str | None] = mapped_column(
        String(64),
        ForeignKey("review_reports.report_id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    input_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    output_tokens: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reserved_usd: Mapped[float] = mapped_column(Float, nullable=False)
    reserved_krw: Mapped[float] = mapped_column(Float, nullable=False)
    actual_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_krw: Mapped[float | None] = mapped_column(Float, nullable=True)
    usd_krw_rate: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class AiFeatureCacheRow(Base):
    __tablename__ = "ai_feature_caches"
    __table_args__ = (
        UniqueConstraint(
            "feature_type",
            "target_id",
            "model",
            "prompt_version",
            name="uq_ai_feature_caches_key",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feature_type: Mapped[str] = mapped_column(String(32), nullable=False)
    target_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    content_json: Mapped[str] = mapped_column(Text, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_usd: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_krw: Mapped[float] = mapped_column(Float, nullable=False)
    usd_krw_rate: Mapped[float] = mapped_column(Float, nullable=False)
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class AiBriefingRow(Base):
    __tablename__ = "ai_briefings"
    __table_args__ = (
        UniqueConstraint(
            "report_id",
            "model",
            "prompt_version",
            name="uq_ai_briefings_report_model_prompt",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(
        String(64),
        ForeignKey("review_reports.report_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(64), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False)
    briefing_json: Mapped[str] = mapped_column(Text, nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    estimated_usd: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_krw: Mapped[float] = mapped_column(Float, nullable=False)
    usd_krw_rate: Mapped[float] = mapped_column(Float, nullable=False)
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class ProposalDecisionRow(Base):
    __tablename__ = "proposal_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    proposal_id: Mapped[str] = mapped_column(String(64), nullable=False)
    proposal_title: Mapped[str] = mapped_column(String(200), nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    reviewer_label: Mapped[str] = mapped_column(String(64), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class OpsRunRow(Base):
    __tablename__ = "ops_runs"

    run_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    kind: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="event_plan")
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    request_json: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_id: Mapped[str] = mapped_column(String(128), nullable=False)
    snapshot_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    rewrite_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    context_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    reward_table_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    documents_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    apply_result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
    updated_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class OpsRunStepRow(Base):
    __tablename__ = "ops_run_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ops_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    step: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    started_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
    ended_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ai_ledger_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("ai_call_ledger.id", ondelete="SET NULL"), nullable=True
    )
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)


class OpsDraftRow(Base):
    __tablename__ = "ops_drafts"
    __table_args__ = (
        UniqueConstraint("run_id", "version", name="uq_ops_drafts_run_version"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ops_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    author: Mapped[str] = mapped_column(String(16), nullable=False)
    content_json: Mapped[str] = mapped_column(Text, nullable=False)
    violations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class OpsAuditLogRow(Base):
    __tablename__ = "ops_audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ops_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    actor_label: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)


class MockOpsAppliedRow(Base):
    __tablename__ = "mock_ops_applied"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    run_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("ops_runs.run_id", ondelete="CASCADE"), index=True, nullable=False
    )
    config_json: Mapped[str] = mapped_column(Text, nullable=False)
    applied_at_utc: Mapped[str] = mapped_column(String(40), nullable=False)
