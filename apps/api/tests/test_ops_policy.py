"""Tests for Subtask 1-0: synthetic ops policy schema and all 11 policy violation codes."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from app.domain.ops_policy import (
    OpsEventConfig,
    RewardGrantItem,
    ScheduledEventRef,
    check_numeric_in_free_text,
    compute_reward_table,
    load_ops_policy,
    validate_ops_event_config,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
FOUNDATION_DIR = REPO_ROOT / "foundation"


def _valid_config(**overrides) -> OpsEventConfig:
    base = {
        "event_kind": "login_bonus",
        "segment": "all",
        "start_day": 15,
        "end_day": 21,
        "rewards": [
            RewardGrantItem(item_id="ITM-GEM", qty_per_user=150),
            RewardGrantItem(item_id="ITM-STAMINA-50", qty_per_user=5),
        ],
        "reward_multiplier": 1.0,
    }
    base.update(overrides)
    return OpsEventConfig(**base)


def test_ops_policy_file_matches_json_schema() -> None:
    policy_raw = json.loads((FOUNDATION_DIR / "ops_policy.json").read_text(encoding="utf-8"))
    schema = json.loads(
        (FOUNDATION_DIR / "schemas" / "ops_policy.schema.json").read_text(encoding="utf-8")
    )
    jsonschema.validate(instance=policy_raw, schema=schema)

    policy = load_ops_policy(FOUNDATION_DIR / "ops_policy.json")
    assert policy.source == "합성 정책"
    assert set(policy.segments) == set(policy.segment_rules.keys())


def test_valid_config_passes_all_rules_and_computes_reward_table() -> None:
    policy = load_ops_policy()
    cfg = _valid_config()
    existing = [
        ScheduledEventRef(
            event_id="LOP-1",
            event_kind="double_reward",
            title="Existing Event",
            start_day=15,
            end_day=18,
        )
    ]
    violations = validate_ops_event_config(
        policy,
        cfg,
        existing_events=existing,
        baseline_dau=100.0,
        free_text_fields={
            "background": "최근 {dau_latest} 지표와 Chapter-3 진행 흐름을 바탕으로 접속 이벤트를 제안합니다.",
            "notice_body": "{period} 동안 {reward_table} 보상을 지급하며 SSR 등급 안내가 포함됩니다.",
        },
    )
    assert violations == []

    table = compute_reward_table(policy, cfg, baseline_dau=100.0)
    assert table.estimated_target_users == 100
    assert table.per_user_total_value == 200.0  # 150*1 + 5*10
    assert table.event_total_value == 20000.0
    assert table.needs_confirmation is True


def test_violation_unknown_item() -> None:
    policy = load_ops_policy()
    cfg = _valid_config(rewards=[RewardGrantItem(item_id="ITM-FAKE", qty_per_user=1)])
    codes = [v.code for v in validate_ops_event_config(policy, cfg)]
    assert "unknown_item" in codes

    # Passing case
    ok_cfg = _valid_config(rewards=[RewardGrantItem(item_id="ITM-GEM", qty_per_user=10)])
    assert "unknown_item" not in [v.code for v in validate_ops_event_config(policy, ok_cfg)]


def test_violation_item_per_user_exceeded() -> None:
    policy = load_ops_policy()
    cfg = _valid_config(rewards=[RewardGrantItem(item_id="ITM-GEM", qty_per_user=301)])
    codes = [v.code for v in validate_ops_event_config(policy, cfg)]
    assert "item_per_user_exceeded" in codes

    # Passing boundary (300)
    ok_cfg = _valid_config(rewards=[RewardGrantItem(item_id="ITM-GEM", qty_per_user=300)])
    assert "item_per_user_exceeded" not in [v.code for v in validate_ops_event_config(policy, ok_cfg)]


def test_violation_per_user_value_exceeded() -> None:
    policy = load_ops_policy()
    # 300*1 + 10*10 + 1*300 = 700 > 600 cap (level_30_plus so no level violation)
    cfg = _valid_config(
        segment="level_30_plus",
        rewards=[
            RewardGrantItem(item_id="ITM-GEM", qty_per_user=300),
            RewardGrantItem(item_id="ITM-STAMINA-50", qty_per_user=10),
            RewardGrantItem(item_id="ITM-SSR-TICKET", qty_per_user=1),
        ],
    )
    codes = [v.code for v in validate_ops_event_config(policy, cfg)]
    assert "per_user_value_exceeded" in codes

    # Passing boundary (300*1 + 1*300 = 600 <= 600)
    ok_cfg = _valid_config(
        segment="level_30_plus",
        rewards=[
            RewardGrantItem(item_id="ITM-GEM", qty_per_user=300),
            RewardGrantItem(item_id="ITM-SSR-TICKET", qty_per_user=1),
        ],
    )
    assert validate_ops_event_config(policy, ok_cfg) == []


def test_violation_event_total_exceeded() -> None:
    policy = load_ops_policy()
    cfg = _valid_config(rewards=[RewardGrantItem(item_id="ITM-GEM", qty_per_user=300)])
    # 20,000 users * 300 = 6,000,000 > 3,000,000 cap
    codes = [
        v.code
        for v in validate_ops_event_config(policy, cfg, estimated_target_users=20000)
    ]
    assert "event_total_exceeded" in codes

    # Passing (10,000 users * 300 = 3,000,000 <= 3,000,000)
    assert validate_ops_event_config(policy, cfg, estimated_target_users=10000) == []


def test_violation_level_restriction() -> None:
    policy = load_ops_policy()
    # new_7d min level 1 cannot receive ITM-SSR-TICKET (usable_min_level 30)
    bad_cfg = _valid_config(
        segment="new_7d",
        rewards=[RewardGrantItem(item_id="ITM-SSR-TICKET", qty_per_user=1)],
    )
    codes = [v.code for v in validate_ops_event_config(policy, bad_cfg)]
    assert "level_restriction" in codes

    # level_30_plus passes
    ok_cfg = _valid_config(
        segment="level_30_plus",
        rewards=[RewardGrantItem(item_id="ITM-SSR-TICKET", qty_per_user=1)],
    )
    assert validate_ops_event_config(policy, ok_cfg) == []


def test_violation_duration_exceeded() -> None:
    policy = load_ops_policy()
    bad_cfg = _valid_config(start_day=10, end_day=40)  # 31 days > 30
    codes = [v.code for v in validate_ops_event_config(policy, bad_cfg)]
    assert "duration_exceeded" in codes

    ok_cfg = _valid_config(start_day=10, end_day=39)  # 30 days <= 30
    assert "duration_exceeded" not in [v.code for v in validate_ops_event_config(policy, ok_cfg)]


def test_violation_schedule_overlap_same_kind() -> None:
    policy = load_ops_policy()
    existing = [
        ScheduledEventRef(
            event_id="LOP-100",
            event_kind="login_bonus",
            title="Existing Login Bonus",
            start_day=10,
            end_day=16,
        )
    ]
    bad_cfg = _valid_config(event_kind="login_bonus", start_day=15, end_day=20)
    codes = [v.code for v in validate_ops_event_config(policy, bad_cfg, existing_events=existing)]
    assert "schedule_overlap_same_kind" in codes

    # Non-overlapping passes
    ok_cfg = _valid_config(event_kind="login_bonus", start_day=17, end_day=22)
    assert validate_ops_event_config(policy, ok_cfg, existing_events=existing) == []


def test_violation_too_many_concurrent() -> None:
    policy = load_ops_policy()
    existing = [
        ScheduledEventRef(
            event_id="LOP-1", event_kind="double_reward", title="E1", start_day=15, end_day=20
        ),
        ScheduledEventRef(
            event_id="LOP-2", event_kind="comeback", title="E2", start_day=16, end_day=19
        ),
    ]
    # 3rd concurrent event on day 16..19 exceeds max_concurrent_events=2
    bad_cfg = _valid_config(event_kind="login_bonus", start_day=15, end_day=18)
    codes = [v.code for v in validate_ops_event_config(policy, bad_cfg, existing_events=existing)]
    assert "too_many_concurrent" in codes

    # Only 1 existing -> total 2 passes
    assert validate_ops_event_config(policy, bad_cfg, existing_events=existing[:1]) == []


def test_violation_unknown_segment_and_unknown_event_kind() -> None:
    policy = load_ops_policy()
    bad_seg = _valid_config(segment="whales_vip")
    assert "unknown_segment" in [v.code for v in validate_ops_event_config(policy, bad_seg)]

    bad_kind = _valid_config(event_kind="flash_sale_unknown")
    assert "unknown_event_kind" in [v.code for v in validate_ops_event_config(policy, bad_kind)]

    assert validate_ops_event_config(policy, _valid_config()) == []


@pytest.mark.parametrize(
    "bad_text",
    [
        "DAU가 15% 늘 것으로 보입니다.",
        "보석 300개를 지급합니다.",
        "7일 동안 참여할 수 있습니다.",
    ],
)
def test_violation_numeric_in_free_text_rejects_digits(bad_text: str) -> None:
    policy = load_ops_policy()
    cfg = _valid_config()
    violations = validate_ops_event_config(
        policy, cfg, free_text_fields={"summary": bad_text}
    )
    assert any(v.code == "numeric_in_free_text" for v in violations)


def test_numeric_in_free_text_allows_placeholders_and_proper_nouns() -> None:
    policy = load_ops_policy()
    good_text = (
        "{period} 동안 {segment_label} 대상으로 {reward_table} 보상을 지급하며, "
        "Stage-3 및 Chapter-3 공략과 v1.3.0 업데이트 안내를 포함합니다."
    )
    assert check_numeric_in_free_text(good_text, proper_nouns=policy.numeric_proper_nouns) == []
    assert validate_ops_event_config(
        policy, _valid_config(), free_text_fields={"summary": good_text}
    ) == []
