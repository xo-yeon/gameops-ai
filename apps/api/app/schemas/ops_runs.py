"""Pydantic v2 schemas for Stage 1 LangGraph operations request runs and Mock Ops API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.domain.ops_policy import (
    OpsEventConfig,
    PolicyViolation,
    RewardComputation,
    RewardGrantItem,
    ScheduledEventRef,
)
from app.schemas.ai import AiStatusResponse

OpsRunStatus = Literal[
    "collecting",
    "drafting",
    "validating",
    "needs_human_edit",
    "awaiting_approval",
    "approved",
    "rejected",
    "applying",
    "applied",
    "apply_failed",
]

OpsRunKind = Literal["event_plan"]
OpsDecisionAction = Literal["approve", "reject", "request_changes"]
OpsAuditAction = Literal["approve", "reject", "request_changes", "edit", "apply", "export"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OpsRunCreateRequest(StrictModel):
    kind: OpsRunKind = "event_plan"
    event_kind: str = Field(min_length=1, max_length=64)
    goal_memo: str = Field(default="", max_length=600)
    segment: str = Field(min_length=1, max_length=64)
    start_day: int = Field(ge=0, le=3650)
    duration_days: int = Field(ge=1, le=90)
    per_user_budget_cap: float | None = Field(default=None, gt=0)
    event_total_budget_cap: float | None = Field(default=None, gt=0)
    source_type: Literal["synthetic", "datalab"] = "synthetic"
    source_id: str = Field(default="eval_activity_drop", min_length=1, max_length=128)
    window_days: int = Field(default=14, ge=1, le=31)
    demo_mode: bool = False


class OpsDraftPlanFields(StrictModel):
    background: str = Field(min_length=1)
    target_metric_id: str = Field(min_length=1)
    target_description: str = Field(min_length=1)
    participation_condition: str = Field(min_length=1)
    risks: list[str] = Field(default_factory=list)
    success_check_plan: str = Field(min_length=1)
    prelaunch_checklist: list[str] = Field(default_factory=list)


class OpsDraftContent(StrictModel):
    plan: OpsDraftPlanFields
    config: OpsEventConfig


class OpsDocumentsTemplates(StrictModel):
    internal_plan_summary: str = Field(min_length=1)
    internal_plan_body: str = Field(min_length=1)
    user_notice_title: str = Field(min_length=1)
    user_notice_body: str = Field(min_length=1)
    user_notice_cautions: list[str] = Field(default_factory=list)


class OpsRenderedDocuments(StrictModel):
    author: Literal["ai", "code_template"]
    templates: OpsDocumentsTemplates
    internal_plan_md: str
    user_notice_md: str
    placeholders_resolved: dict[str, str]


class OpsRunContextSnapshot(StrictModel):
    snapshot_id: str
    world_name: str
    latest_utc_date: str | None
    latest_day_index: int
    window_days: int
    baseline_dau: float
    latest_dau: float | None
    dau_avg_7d: float | None
    stage_failure_rate: float | None
    currency_supply: float | None
    currency_sink: float | None
    purchase_amount_usd: float | None
    available_metric_ids: list[str] = Field(
        default_factory=lambda: [
            "dau",
            "currency_supply",
            "currency_sink",
            "stage_failure_rate",
            "purchase_count",
            "purchase_amount_usd",
        ]
    )
    existing_events: list[ScheduledEventRef] = Field(default_factory=list)


class OpsRunStepItem(StrictModel):
    id: int
    step: str
    status: str
    started_at_utc: str
    ended_at_utc: str
    duration_ms: int
    ai_ledger_id: int | None
    error_code: str | None
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_krw: float | None = None


class OpsDraftVersionItem(StrictModel):
    id: int
    version: int
    author: Literal["ai", "human"]
    content: OpsDraftContent
    violations: list[PolicyViolation]
    created_at_utc: str


class OpsAuditLogItem(StrictModel):
    id: int
    actor_label: str
    action: str
    note: str
    created_at_utc: str


class OpsApplyResult(StrictModel):
    idempotency_key: str
    attempts: int
    status: Literal["applied", "apply_failed"]
    mock_event_id: int | None = None
    applied_at_utc: str | None = None
    error_message: str | None = None


class OpsRunSummaryItem(StrictModel):
    run_id: str
    kind: str
    status: OpsRunStatus
    source_type: str
    source_id: str
    snapshot_id: str | None
    event_kind: str
    segment: str
    rewrite_count: int
    total_ai_krw: float
    created_at_utc: str
    updated_at_utc: str


class OpsRunListResponse(StrictModel):
    runs: list[OpsRunSummaryItem]


class OpsRunDetailResponse(StrictModel):
    run_id: str
    kind: str
    status: OpsRunStatus
    request: OpsRunCreateRequest
    source_type: str
    source_id: str
    snapshot_id: str | None
    rewrite_count: int
    context: OpsRunContextSnapshot | None
    steps: list[OpsRunStepItem]
    drafts: list[OpsDraftVersionItem]
    latest_violations: list[PolicyViolation]
    reward_table: RewardComputation | None
    documents: OpsRenderedDocuments | None
    apply_result: OpsApplyResult | None
    audit_log: list[OpsAuditLogItem]
    total_input_tokens: int
    total_output_tokens: int
    total_ai_krw: float
    total_duration_ms: int
    ai_status: AiStatusResponse
    created_at_utc: str
    updated_at_utc: str


class OpsDraftSaveRequest(StrictModel):
    actor_label: str = Field(default="liveops-lead", min_length=1, max_length=64)
    note: str = Field(default="", max_length=500)
    content: OpsDraftContent


class OpsSimulateRequest(StrictModel):
    segment: str | None = Field(default=None, min_length=1, max_length=64)
    start_day: int | None = Field(default=None, ge=0, le=3650)
    end_day: int | None = Field(default=None, ge=0, le=3650)
    rewards: list[RewardGrantItem]
    reward_multiplier: float = Field(default=1.0, gt=0, le=10.0)
    estimated_target_users: int | None = Field(default=None, ge=1)


class OpsSimulateResponse(StrictModel):
    passed: bool
    violations: list[PolicyViolation]
    reward_table: RewardComputation


class OpsDecisionRequest(StrictModel):
    action: OpsDecisionAction
    actor_label: str = Field(default="liveops-lead", min_length=1, max_length=64)
    note: str = Field(default="", max_length=500)


class OpsApplyRequest(StrictModel):
    actor_label: str = Field(default="liveops-lead", min_length=1, max_length=64)
    note: str = Field(default="", max_length=500)


class MockOpsApplyEventRequest(StrictModel):
    run_id: str = Field(min_length=1, max_length=64)
    config: OpsEventConfig


class MockOpsEventRecord(StrictModel):
    id: int
    idempotency_key: str
    run_id: str
    config: OpsEventConfig
    applied_at_utc: str
    reused: bool = False


class MockOpsEventListResponse(StrictModel):
    events: list[MockOpsEventRecord]
