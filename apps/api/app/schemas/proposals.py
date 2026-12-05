from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.ai import AiStatusResponse
from app.schemas.trends import TrendSnapshot

ProposalDecisionType = Literal["adopted", "deferred", "rejected"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EventProposalItem(StrictModel):
    proposal_id: str = Field(min_length=1, max_length=64)
    event_type: str = Field(min_length=1)
    title: str = Field(min_length=1, max_length=200)
    target_segment: str = Field(min_length=1)
    duration_days: int = Field(ge=1, le=30)
    target_metric_id: str = Field(min_length=1)
    evidence_metric_ids: list[str] = Field(min_length=1)
    evidence_event_ids: list[str] = Field(min_length=1)
    rationale: str = Field(min_length=1)
    risks: list[str] = Field(min_length=1)
    verification_plan: str = Field(min_length=1)


class EventProposalContent(StrictModel):
    summary: str = Field(min_length=1)
    insufficient_data: bool
    proposals: list[EventProposalItem] = Field(max_length=3)
    limitations: list[str] = Field(min_length=1)


class ProposalMetadata(StrictModel):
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


class ProposalDecisionRecord(StrictModel):
    id: int
    snapshot_id: str
    proposal_id: str
    proposal_title: str
    decision: ProposalDecisionType
    reviewer_label: str
    note: str
    created_at_utc: str


class ProposalDecisionCreateRequest(StrictModel):
    snapshot_id: str = Field(min_length=1, max_length=64)
    proposal_id: str = Field(min_length=1, max_length=64)
    proposal_title: str = Field(min_length=1, max_length=200)
    decision: ProposalDecisionType
    reviewer_label: str = Field(default="liveops-lead", min_length=1, max_length=64)
    note: str = Field(default="", max_length=1000)


class ProposalGenerateRequest(StrictModel):
    source_type: Literal["synthetic", "datalab"] = "synthetic"
    source_id: str = Field(min_length=1, max_length=128)
    days: int = Field(default=14, ge=1, le=31)


class ProposalContextResponse(StrictModel):
    snapshot: TrendSnapshot
    is_insufficient_for_proposals: bool
    insufficient_reason: str | None
    content: EventProposalContent | None
    metadata: ProposalMetadata | None
    decisions: list[ProposalDecisionRecord]
    ai_status: AiStatusResponse
