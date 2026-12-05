from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai import AiStatusResponse


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrendMetricDefinition(StrictModel):
    numerator: str
    denominator: str
    period: str
    caveat: str


class TrendMetricSummary(StrictModel):
    metric_id: str
    label: str
    unit: str
    available: bool
    unavailable_reason: str | None = None
    definition: TrendMetricDefinition
    latest_value: float | None = None
    yesterday_value: float | None = None
    prev_7d_avg: float | None = None
    vs_yesterday_delta: float | None = None
    vs_yesterday_pct: float | None = None
    vs_7d_avg_delta: float | None = None
    vs_7d_avg_pct: float | None = None
    priority_score: float = 0.0
    priority_rank: int | None = None


class TrendDailyPoint(StrictModel):
    day_index: int
    utc_date: str
    dau: int | None
    sessions: int | None
    currency_supply: float | None
    currency_sink: float | None
    stage_attempts: int | None = None
    stage_failures: int | None = None
    stage_failure_rate: float | None = None
    purchase_count: int | None = None
    purchase_amount_usd: float | None = None
    active_events: list[str] = Field(default_factory=list)
    patches: list[str] = Field(default_factory=list)


class TrendPriorityItem(StrictModel):
    rank: int
    metric_id: str
    label: str
    direction: Literal["up", "down", "warning"]
    latest_value: float | None
    unit: str
    vs_yesterday_pct: float | None
    vs_7d_avg_pct: float | None
    reason: str


class LiveOpsEventSummary(StrictModel):
    liveops_id: str
    event_kind: str
    title: str
    start_day: int
    end_day: int
    reward_multiplier: float


class PatchSummary(StrictModel):
    patch_id: str
    game_version: str
    release_day: int
    title: str
    notes: str


class TrendSnapshot(StrictModel):
    snapshot_id: str
    source_type: Literal["synthetic", "datalab"]
    source_id: str
    world_name: str
    epoch_start_utc: str
    window_days: int
    latest_day_index: int | None
    latest_utc_date: str | None
    is_insufficient_data: bool
    data_warnings: list[str]
    metrics: list[TrendMetricSummary]
    priority_items: list[TrendPriorityItem]
    daily_series: list[TrendDailyPoint]
    liveops_events: list[LiveOpsEventSummary]
    patches: list[PatchSummary]
    limitations: list[str]


class TrendSourceItem(StrictModel):
    source_type: Literal["synthetic", "datalab"]
    source_id: str
    name: str
    description: str
    available_days: int


class TrendSourcesResponse(StrictModel):
    synthetic_presets: list[TrendSourceItem]
    datalab_configured: bool
    datalab_worlds: list[TrendSourceItem]
    datalab_error: str | None = None


class TrendNotableChange(StrictModel):
    metric_id: str = Field(min_length=1)
    latest_value: float
    reference_value: float | None = None
    change_description: str = Field(min_length=1)


class TrendBriefingContent(StrictModel):
    summary: str = Field(min_length=1)
    notable_changes: list[TrendNotableChange]
    cause_hypotheses: list[str]
    recommended_checks: list[str]
    limitations: list[str]


class TrendBriefingMetadata(StrictModel):
    snapshot_id: str
    provider: str
    model: str
    prompt_version: str
    input_tokens: int
    output_tokens: int
    estimated_usd: float
    estimated_krw: float
    usd_krw_rate: float
    cached: bool
    created_at_utc: str
    is_estimate: bool = True


class TrendSnapshotResponse(StrictModel):
    snapshot: TrendSnapshot
    briefing: TrendBriefingContent | None
    metadata: TrendBriefingMetadata | None
    ai_status: AiStatusResponse


class TrendBriefingRequest(StrictModel):
    source_type: Literal["synthetic", "datalab"] = "synthetic"
    source_id: str = Field(min_length=1, max_length=128)
    days: int = Field(default=14, ge=1, le=31)
