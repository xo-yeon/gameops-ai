from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

RewardVerdict = Literal[
    "normal_grant",
    "log_duplicate_only",
    "actual_duplicate_grant",
    "insufficient_record",
]

REWARD_TO_GENERAL_VERDICT: dict[RewardVerdict, str] = {
    "normal_grant": "false_positive",
    "log_duplicate_only": "ingestion_bug",
    "actual_duplicate_grant": "needs_investigation",
    "insufficient_record": "needs_investigation",
}


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RewardTxDetail(StrictModel):
    event_id: str
    transaction_id: str
    virtual_tick: int
    utc_time: str
    user_id: str
    source: str
    currency: str
    delta: float
    balance_before: float | None
    balance_after: float
    game_version: str


class RewardTimelineItem(StrictModel):
    event_id: str
    transaction_id: str
    virtual_tick: int
    utc_time: str
    source: str
    currency: str
    delta: float
    balance_after: float
    is_highlighted: bool = False
    flag: str | None = None


class RewardVerdictRecord(StrictModel):
    id: int
    report_id: str
    case_id: str
    verdict: RewardVerdict
    mapped_general_verdict: str
    reviewer_label: str
    note: str
    created_at_utc: str


class RewardReviewCase(StrictModel):
    case_id: str
    report_id: str
    suggested_classification: RewardVerdict
    classification_reason: str
    user_id: str
    source: str
    currency: str
    amount: float
    tick_gap_seconds: int
    same_transaction_id: bool
    balance_assessment: str
    left_tx: RewardTxDetail
    right_tx: RewardTxDetail
    timeline: list[RewardTimelineItem]
    verdicts: list[RewardVerdictRecord] = Field(default_factory=list)


class RewardVerdictCreateRequest(StrictModel):
    report_id: str = Field(min_length=1, max_length=64)
    verdict: RewardVerdict
    reviewer_label: str = Field(default="operator", min_length=1, max_length=64)
    note: str = Field(default="", max_length=1000)


class RewardCasesResponse(StrictModel):
    report_id: str | None
    dataset_label: str | None
    verdict_mapping_note: str
    cases: list[RewardReviewCase]
