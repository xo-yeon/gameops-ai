"""Pure synthetic operations policy loader, validator, and reward calculator."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.config import settings


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PolicyItem(StrictModel):
    item_id: str = Field(min_length=2, max_length=64)
    name: str = Field(min_length=1, max_length=80)
    value: float = Field(gt=0)
    max_per_user_per_event: int = Field(ge=1)
    usable_min_level: int = Field(ge=1)


class SegmentRule(StrictModel):
    label: str = Field(min_length=1)
    guaranteed_min_level: int = Field(ge=1)
    estimated_dau_ratio: float = Field(gt=0, le=1.0)


class OpsPolicy(StrictModel):
    schema_version: str = Field(pattern=r"^gameops-ops-policy-1$")
    source: str = Field(min_length=1)
    currency_unit: str = Field(min_length=1)
    items: list[PolicyItem] = Field(min_length=1)
    per_user_value_cap: float = Field(gt=0)
    event_total_value_cap: float = Field(gt=0)
    max_duration_days: int = Field(ge=1)
    max_concurrent_events: int = Field(ge=1)
    no_overlap_same_kind: bool
    segments: list[str] = Field(min_length=1)
    segment_rules: dict[str, SegmentRule]
    event_kinds: list[str] = Field(min_length=1)
    numeric_proper_nouns: list[str] = Field(default_factory=list)

    def item_map(self) -> dict[str, PolicyItem]:
        return {item.item_id: item for item in self.items}


class RewardGrantItem(StrictModel):
    item_id: str = Field(min_length=1, max_length=64)
    qty_per_user: int = Field(ge=1)


class OpsEventConfig(StrictModel):
    event_kind: str = Field(min_length=1, max_length=64)
    segment: str = Field(min_length=1, max_length=64)
    start_day: int = Field(ge=0)
    end_day: int = Field(ge=0)
    rewards: list[RewardGrantItem] = Field(default_factory=list)
    reward_multiplier: float = Field(default=1.0, gt=0, le=10.0)


class ScheduledEventRef(StrictModel):
    event_id: str
    event_kind: str
    title: str
    start_day: int
    end_day: int


class PolicyViolation(StrictModel):
    code: str
    field: str
    message: str
    limit: float | int | str | None = None
    actual: float | int | str | None = None


class RewardTableRow(StrictModel):
    item_id: str
    item_name: str
    qty_per_user: int
    unit_value: float
    per_user_value: float
    estimated_target_users: int
    total_value: float
    source: str = "코드 계산 · 합성 정책"
    needs_confirmation: bool = True


class RewardComputation(StrictModel):
    currency_unit: str
    segment: str
    segment_label: str
    estimated_target_users: int
    estimated_dau_basis: float
    segment_ratio: float
    per_user_total_value: float
    event_total_value: float
    rows: list[RewardTableRow]
    needs_confirmation: bool = True
    source_note: str = "합성 정책 비율 및 코드 계산 기준 (확정 필요)"


_PLACEHOLDER_RE = re.compile(r"\{[A-Za-z_][A-Za-z0-9_]*\}")
_DIGIT_RUN_RE = re.compile(r"\d+(?:[.,]\d+)*")


def load_ops_policy(policy_path: Path | None = None) -> OpsPolicy:
    path = policy_path or (settings.foundation_dir / "ops_policy.json")
    raw = json.loads(path.read_text(encoding="utf-8"))
    return OpsPolicy.model_validate(raw)


def check_numeric_in_free_text(
    text: str,
    *,
    proper_nouns: list[str] | None = None,
) -> list[str]:
    """Return any numeric tokens left in free text after stripping placeholders and allowed proper nouns."""
    cleaned = _PLACEHOLDER_RE.sub(" ", text)
    if proper_nouns:
        # Remove longer registered proper nouns first so substrings don't shadow them.
        for noun in sorted(proper_nouns, key=len, reverse=True):
            if noun:
                cleaned = re.sub(re.escape(noun), " ", cleaned, flags=re.IGNORECASE)
    return _DIGIT_RUN_RE.findall(cleaned)


def estimate_target_users(
    policy: OpsPolicy,
    segment: str,
    baseline_dau: float,
) -> tuple[int, float]:
    rule = policy.segment_rules.get(segment)
    ratio = rule.estimated_dau_ratio if rule is not None else 1.0
    safe_dau = max(1.0, float(baseline_dau))
    est = max(1, int(math.ceil(safe_dau * ratio)))
    return est, ratio


def compute_reward_table(
    policy: OpsPolicy,
    config: OpsEventConfig,
    *,
    baseline_dau: float = 100.0,
    estimated_target_users_override: int | None = None,
) -> RewardComputation:
    items = policy.item_map()
    est_users, ratio = estimate_target_users(policy, config.segment, baseline_dau)
    if estimated_target_users_override is not None and estimated_target_users_override >= 1:
        est_users = int(estimated_target_users_override)

    rule = policy.segment_rules.get(config.segment)
    seg_label = rule.label if rule is not None else config.segment

    rows: list[RewardTableRow] = []
    per_user_total = 0.0
    for grant in config.rewards:
        item = items.get(grant.item_id)
        if item is None:
            continue
        per_user_val = round(item.value * grant.qty_per_user, 2)
        total_val = round(per_user_val * est_users, 2)
        per_user_total = round(per_user_total + per_user_val, 2)
        rows.append(
            RewardTableRow(
                item_id=item.item_id,
                item_name=item.name,
                qty_per_user=grant.qty_per_user,
                unit_value=item.value,
                per_user_value=per_user_val,
                estimated_target_users=est_users,
                total_value=total_val,
            )
        )

    event_total = round(per_user_total * est_users, 2)
    return RewardComputation(
        currency_unit=policy.currency_unit,
        segment=config.segment,
        segment_label=seg_label,
        estimated_target_users=est_users,
        estimated_dau_basis=round(max(1.0, float(baseline_dau)), 2),
        segment_ratio=ratio,
        per_user_total_value=per_user_total,
        event_total_value=event_total,
        rows=rows,
    )


def _ranges_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start <= b_end and b_start <= a_end


def validate_ops_event_config(
    policy: OpsPolicy,
    config: OpsEventConfig,
    *,
    existing_events: list[ScheduledEventRef] | tuple[ScheduledEventRef, ...] = (),
    baseline_dau: float = 100.0,
    estimated_target_users: int | None = None,
    per_user_value_cap_override: float | None = None,
    event_total_value_cap_override: float | None = None,
    free_text_fields: dict[str, str] | None = None,
) -> list[PolicyViolation]:
    """Pure deterministic policy validator for event plan configs and free-text fields."""
    violations: list[PolicyViolation] = []
    items = policy.item_map()

    # 1. Event kind
    if config.event_kind not in policy.event_kinds:
        violations.append(
            PolicyViolation(
                code="unknown_event_kind",
                field="event_kind",
                message=f"정책에 등록되지 않은 이벤트 유형입니다: '{config.event_kind}'",
                limit=", ".join(policy.event_kinds),
                actual=config.event_kind,
            )
        )

    # 2. Target segment
    segment_valid = config.segment in policy.segments
    if not segment_valid:
        violations.append(
            PolicyViolation(
                code="unknown_segment",
                field="segment",
                message=f"정책에 등록되지 않은 대상 구간입니다: '{config.segment}'",
                limit=", ".join(policy.segments),
                actual=config.segment,
            )
        )

    # 3. Duration
    duration_days = config.end_day - config.start_day + 1
    if config.end_day < config.start_day or duration_days > policy.max_duration_days:
        violations.append(
            PolicyViolation(
                code="duration_exceeded",
                field="end_day",
                message=(
                    f"이벤트 기간({duration_days}일)이 허용 범위(1~{policy.max_duration_days}일)를 벗어났습니다."
                ),
                limit=policy.max_duration_days,
                actual=duration_days,
            )
        )

    # 4 & 5. Schedule overlaps (same kind & concurrent limit)
    if config.end_day >= config.start_day:
        if policy.no_overlap_same_kind:
            same_kind_overlaps = [
                ev
                for ev in existing_events
                if ev.event_kind == config.event_kind
                and _ranges_overlap(config.start_day, config.end_day, ev.start_day, ev.end_day)
            ]
            for ev in same_kind_overlaps:
                violations.append(
                    PolicyViolation(
                        code="schedule_overlap_same_kind",
                        field="start_day",
                        message=(
                            f"동일 유형('{config.event_kind}') 이벤트 '{ev.event_id}'(Day {ev.start_day}~{ev.end_day})와 일정이 겹칩니다."
                        ),
                        limit="동일 유형 중복 불가",
                        actual=f"{ev.event_id} (Day {ev.start_day}~{ev.end_day})",
                    )
                )

        # Max concurrent events on any day in the proposed range
        max_day_concurrent = 1
        worst_day = config.start_day
        check_end = min(config.end_day, config.start_day + policy.max_duration_days + 30)
        for day in range(config.start_day, check_end + 1):
            active_existing = sum(
                1 for ev in existing_events if ev.start_day <= day <= ev.end_day
            )
            total_concurrent = active_existing + 1
            if total_concurrent > max_day_concurrent:
                max_day_concurrent = total_concurrent
                worst_day = day
        if max_day_concurrent > policy.max_concurrent_events:
            violations.append(
                PolicyViolation(
                    code="too_many_concurrent",
                    field="start_day",
                    message=(
                        f"Day {worst_day}에 동시 진행 이벤트가 {max_day_concurrent}건으로 상한({policy.max_concurrent_events}건)을 초과합니다."
                    ),
                    limit=policy.max_concurrent_events,
                    actual=max_day_concurrent,
                )
            )

    # 6, 7, 8. Items: unknown_item, item_per_user_exceeded, level_restriction
    qty_by_item: dict[str, int] = {}
    seg_rule = policy.segment_rules.get(config.segment) if segment_valid else None
    per_user_total = 0.0

    for idx, grant in enumerate(config.rewards):
        item = items.get(grant.item_id)
        if item is None:
            violations.append(
                PolicyViolation(
                    code="unknown_item",
                    field=f"rewards[{idx}].item_id",
                    message=f"정책에 등록되지 않은 아이템 ID입니다: '{grant.item_id}'",
                    limit=", ".join(sorted(items.keys())),
                    actual=grant.item_id,
                )
            )
            continue

        qty_by_item[grant.item_id] = qty_by_item.get(grant.item_id, 0) + grant.qty_per_user
        per_user_total = round(per_user_total + item.value * grant.qty_per_user, 2)

        if seg_rule is not None and item.usable_min_level > seg_rule.guaranteed_min_level:
            violations.append(
                PolicyViolation(
                    code="level_restriction",
                    field=f"rewards[{idx}].item_id",
                    message=(
                        f"아이템 '{item.name}'({item.item_id})은 레벨 {item.usable_min_level} 이상 전용이지만, "
                        f"대상 구간 '{config.segment}'의 최소 보장 레벨은 {seg_rule.guaranteed_min_level}입니다."
                    ),
                    limit=item.usable_min_level,
                    actual=seg_rule.guaranteed_min_level,
                )
            )

    for item_id, total_qty in qty_by_item.items():
        item = items[item_id]
        if total_qty > item.max_per_user_per_event:
            violations.append(
                PolicyViolation(
                    code="item_per_user_exceeded",
                    field=f"rewards.{item_id}",
                    message=(
                        f"아이템 '{item.name}'({item_id})의 1인당 지급 수량({total_qty})이 "
                        f"상한({item.max_per_user_per_event})을 초과했습니다."
                    ),
                    limit=item.max_per_user_per_event,
                    actual=total_qty,
                )
            )

    # 9. Per-user value cap (user budget can only tighten, never loosen, policy cap)
    effective_per_user_cap = policy.per_user_value_cap
    if per_user_value_cap_override is not None and per_user_value_cap_override > 0:
        effective_per_user_cap = min(effective_per_user_cap, float(per_user_value_cap_override))

    if per_user_total > effective_per_user_cap:
        violations.append(
            PolicyViolation(
                code="per_user_value_exceeded",
                field="rewards",
                message=(
                    f"1인당 보상 가치 합계({per_user_total:g} {policy.currency_unit})가 "
                    f"상한({effective_per_user_cap:g} {policy.currency_unit})을 초과했습니다."
                ),
                limit=effective_per_user_cap,
                actual=per_user_total,
            )
        )

    # 10. Event total value cap
    est_users, _ratio = estimate_target_users(policy, config.segment, baseline_dau)
    if estimated_target_users is not None and estimated_target_users >= 1:
        est_users = int(estimated_target_users)
    event_total = round(per_user_total * est_users, 2)

    effective_total_cap = policy.event_total_value_cap
    if event_total_value_cap_override is not None and event_total_value_cap_override > 0:
        effective_total_cap = min(effective_total_cap, float(event_total_value_cap_override))

    if event_total > effective_total_cap:
        violations.append(
            PolicyViolation(
                code="event_total_exceeded",
                field="rewards",
                message=(
                    f"예상 대상자({est_users:,}명) × 1인 가치({per_user_total:g}) = "
                    f"총 {event_total:,.0f} {policy.currency_unit}로 이벤트 총액 한도({effective_total_cap:,.0f})를 초과했습니다."
                ),
                limit=effective_total_cap,
                actual=event_total,
            )
        )

    # 11. Free-text numeric rule (digits forbidden except placeholders and registered proper nouns)
    if free_text_fields:
        for field_name, text in free_text_fields.items():
            if not text:
                continue
            bad_numbers = check_numeric_in_free_text(
                text, proper_nouns=policy.numeric_proper_nouns
            )
            if bad_numbers:
                violations.append(
                    PolicyViolation(
                        code="numeric_in_free_text",
                        field=field_name,
                        message=(
                            f"자유 문장 필드 '{field_name}'에 직접 작성된 숫자({', '.join(bad_numbers)})가 포함되었습니다. "
                            "수치는 자리표시자({reward_table}, {period} 등)로 작성해야 합니다."
                        ),
                        limit="자유 문장 내 숫자 0건 (등록 고유명사 제외)",
                        actual=", ".join(bad_numbers),
                    )
                )

    return violations


def format_violations_summary(violations: list[PolicyViolation]) -> list[dict[str, Any]]:
    return [v.model_dump(mode="json") for v in violations]
