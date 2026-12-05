from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BriefingFinding(StrictModel):
    candidate_id: str = Field(min_length=1)
    explanation: str = Field(min_length=1)
    possible_causes: list[str]
    recommended_checks: list[str]
    evidence_event_ids: list[str]


class BriefingContent(StrictModel):
    summary: str = Field(min_length=1)
    findings: list[BriefingFinding]
    limitations: list[str]


class AiBudgetSummary(StrictModel):
    utc_month: str
    monthly_cap_krw: float
    month_spent_krw: float
    month_remaining_krw: float
    usd_krw_rate: float
    is_estimate: bool = True


class AiStatusResponse(StrictModel):
    enabled: bool
    key_configured: bool
    ready: bool
    provider: str
    model: str
    prompt_version: str
    budget: AiBudgetSummary
    reason: str | None = None


class BriefingMetadata(StrictModel):
    report_id: str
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


class BriefingResponse(StrictModel):
    briefing: BriefingContent | None
    metadata: BriefingMetadata | None
    ai_status: AiStatusResponse


class AiCallLedgerItem(StrictModel):
    id: int
    called_at_utc: str
    utc_month: str
    report_id: str
    provider: str
    model: str
    prompt_version: str
    input_tokens: int | None
    output_tokens: int | None
    reserved_usd: float
    reserved_krw: float
    actual_usd: float | None
    actual_krw: float | None
    effective_krw: float
    usd_krw_rate: float
    status: str
    error_code: str | None


class AiUsageResponse(StrictModel):
    ai_status: AiStatusResponse
    total_calls_in_month: int
    succeeded_calls_in_month: int
    ledger: list[AiCallLedgerItem]
