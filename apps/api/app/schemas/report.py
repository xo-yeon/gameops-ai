from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.observation import ObservationEvent


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ObservationWindow(StrictModel):
    until_tick: int = Field(ge=0)
    completed_utc_days: int = Field(ge=0)
    has_partial_day: bool
    partial_day_utc: str | None
    total_events: int = Field(ge=0)
    deduped_events: int = Field(ge=0)


class DailyAnnotation(StrictModel):
    annotation_id: str
    type: Literal["patch", "event", "maintenance"]
    virtual_tick: int = Field(ge=0)
    label: str
    game_version: str | None = None


class DailyMetric(StrictModel):
    day_index: int = Field(ge=0)
    utc_date: str
    is_partial: bool
    dau: int = Field(ge=0)
    session_count: int = Field(ge=0)
    currency_supply: float = Field(ge=0)
    currency_sink: float = Field(ge=0)
    net_currency_delta: float
    supply_per_active_user: float = Field(ge=0)
    top1_user_supply_share: float = Field(ge=0, le=1)
    top1_user_id: str | None
    game_versions: list[str]
    annotations: list[DailyAnnotation]


class TransportRetryDuplicate(StrictModel):
    transaction_id: str
    event_ids: list[str]
    reason: str


class BusinessRewardDuplicate(StrictModel):
    user_id: str
    source: str
    delta: float
    event_ids: list[str]
    transaction_ids: list[str]
    tick_gap_seconds: int = Field(ge=0)


class LedgerBalanceMismatch(StrictModel):
    user_id: str
    currency: str
    event_id: str
    previous_event_id: str
    expected_balance: float
    observed_balance: float


class DataQualityReport(StrictModel):
    transport_retry_duplicates: list[TransportRetryDuplicate]
    business_reward_duplicates: list[BusinessRewardDuplicate]
    ledger_balance_mismatches: list[LedgerBalanceMismatch]
    out_of_window_events: list[str]


AnomalyCategory = Literal[
    "activity_drop",
    "currency_supply_surge",
    "supply_concentration",
    "sink_ratio_drop",
    "business_reward_duplicate",
    "ledger_balance_mismatch",
    "insufficient_data",
]


class AnomalyCandidate(StrictModel):
    candidate_id: str
    category: AnomalyCategory
    severity: Literal["info", "medium", "high"]
    title: str
    summary: str
    baseline_value: float | str | None
    recent_value: float | str | None
    evidence_event_ids: list[str]
    temporal_context: list[str]
    uncertainty: str
    recommended_checks: list[str]


class ReviewReport(StrictModel):
    schema_version: Literal["gameops-review-report-1"] = "gameops-review-report-1"
    report_id: str
    generated_at_utc: str
    engine_version: str
    input_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    input_source: Literal["synthetic", "approved_readonly"]
    dataset_label: str | None = None
    epoch_start_utc: str | None = None
    status: Literal["normal", "review_needed", "insufficient_data"]
    observation_window: ObservationWindow
    metric_definitions: dict[str, str]
    daily_metrics: list[DailyMetric]
    data_quality: DataQualityReport
    anomaly_candidates: list[AnomalyCandidate]
    limitations: list[str]


TriageVerdict = Literal[
    "false_positive",
    "needs_investigation",
    "intended_patch",
    "ingestion_bug",
]


class TriageCreateRequest(StrictModel):
    candidate_id: str = Field(min_length=1, max_length=64)
    verdict: TriageVerdict
    reviewer_label: str = Field(default="operator", min_length=1, max_length=64)
    note: str = Field(default="", max_length=500)


class TriageRecord(StrictModel):
    id: int
    report_id: str
    candidate_id: str
    verdict: TriageVerdict
    reviewer_label: str
    note: str
    created_at_utc: str


class ReportSummaryItem(StrictModel):
    report_id: str
    dataset_label: str | None
    input_source: str
    status: Literal["normal", "review_needed", "insufficient_data"]
    engine_version: str
    input_sha256: str
    anomaly_count: int
    triage_count: int
    generated_at_utc: str


class FixtureSummary(StrictModel):
    fixture_id: str
    filename: str
    dataset_label: str
    source: str
    event_count: int
    completed_utc_days: int
    has_partial_day: bool


class AnalyzeResponse(StrictModel):
    report: ReviewReport
    triage_records: list[TriageRecord]
    evidence_events: list[ObservationEvent] | None = None
    persisted: bool


class DailyMetricDiffRow(StrictModel):
    day_index: int = Field(ge=0)
    utc_date_a: str | None
    utc_date_b: str | None
    is_partial_a: bool
    is_partial_b: bool
    dau_a: int | None
    dau_b: int | None
    dau_delta: int | None
    supply_a: float | None
    supply_b: float | None
    supply_delta: float | None
    sink_a: float | None
    sink_b: float | None
    sink_delta: float | None
    top1_share_a: float | None
    top1_share_b: float | None


class AnomalyDiffItem(StrictModel):
    change: Literal["added", "removed", "persisted"]
    category: AnomalyCategory
    candidate_a: AnomalyCandidate | None
    candidate_b: AnomalyCandidate | None


class ReportComparisonResponse(StrictModel):
    report_a: ReviewReport
    report_b: ReviewReport
    warnings: list[str]
    daily_metric_diffs: list[DailyMetricDiffRow]
    anomaly_diffs: list[AnomalyDiffItem]
    limitations: list[str]
