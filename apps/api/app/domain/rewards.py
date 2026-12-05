from __future__ import annotations

import hashlib
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.domain.analyzer import BUSINESS_DUP_WINDOW_SECONDS
from app.schemas.observation import CurrencyChangedEvent, ObservationInput
from app.schemas.report import ReviewReport
from app.schemas.rewards import (
    RewardReviewCase,
    RewardTimelineItem,
    RewardTxDetail,
    RewardVerdict,
)

NORMAL_COMPARISON_MAX_GAP_SECONDS = 86400  # Compare same-source grants within 24h


def _format_utc(epoch_start_utc: str | None, virtual_tick: int) -> str:
    if not epoch_start_utc:
        day = virtual_tick // 86400
        rem = virtual_tick % 86400
        h, m, s = rem // 3600, (rem % 3600) // 60, rem % 60
        return f"Day {day} {h:02d}:{m:02d}:{s:02d}"
    base = datetime.strptime(epoch_start_utc, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    return (base + timedelta(seconds=virtual_tick)).strftime("%Y-%m-%d %H:%M:%S UTC")


def _case_id(report_id: str, left_eid: str, right_eid: str) -> str:
    digest = hashlib.sha256(
        f"{report_id}:{left_eid}:{right_eid}".encode("utf-8")
    ).hexdigest()[:10].upper()
    return f"RWD-{digest}"


def extract_reward_review_cases(
    obs: ObservationInput, report: ReviewReport
) -> list[RewardReviewCase]:
    in_window = [
        ev
        for ev in sorted(obs.events, key=lambda e: (e.virtual_tick, e.event_id))
        if ev.virtual_tick <= obs.until_tick and ev.event_type == "currency_changed"
    ]
    if not in_window:
        return []

    mismatch_eids: set[str] = set()
    for m in report.data_quality.ledger_balance_mismatches:
        mismatch_eids.add(m.event_id)
        mismatch_eids.add(m.previous_event_id)

    retry_tx_ids: set[str] = {
        dup.transaction_id for dup in report.data_quality.transport_retry_duplicates
    }

    # Build per-wallet ordered currency events and balance_before lookup
    by_wallet: dict[tuple[str, str], list[CurrencyChangedEvent]] = defaultdict(list)
    for ev in in_window:
        by_wallet[(ev.user_id, ev.payload.currency)].append(ev)

    balance_before_map: dict[str, float | None] = {}
    for _wallet, events in by_wallet.items():
        seen_tx: set[str] = set()
        prev_bal: float | None = None
        for ev in events:
            if ev.payload.transaction_id in seen_tx:
                # Transport retry: same prior balance context as original tx
                balance_before_map[ev.event_id] = prev_bal
            else:
                balance_before_map[ev.event_id] = prev_bal
                prev_bal = ev.payload.balance_after
                seen_tx.add(ev.payload.transaction_id)

    def _to_tx_detail(ev: CurrencyChangedEvent) -> RewardTxDetail:
        return RewardTxDetail(
            event_id=ev.event_id,
            transaction_id=ev.payload.transaction_id,
            virtual_tick=ev.virtual_tick,
            utc_time=_format_utc(obs.epoch_start_utc, ev.virtual_tick),
            user_id=ev.user_id,
            source=ev.payload.source,
            currency=ev.payload.currency,
            delta=ev.payload.delta,
            balance_before=balance_before_map.get(ev.event_id),
            balance_after=ev.payload.balance_after,
            game_version=ev.game_version,
        )

    def _build_timeline(
        wallet: tuple[str, str], highlight_ids: set[str]
    ) -> list[RewardTimelineItem]:
        items: list[RewardTimelineItem] = []
        seen_tx: set[str] = set()
        for ev in by_wallet[wallet]:
            flag: str | None = None
            if ev.payload.transaction_id in seen_tx:
                flag = "전송 재시도 중복 로그"
            elif ev.event_id in mismatch_eids:
                flag = "잔액 기록 불일치"
            seen_tx.add(ev.payload.transaction_id)
            items.append(
                RewardTimelineItem(
                    event_id=ev.event_id,
                    transaction_id=ev.payload.transaction_id,
                    virtual_tick=ev.virtual_tick,
                    utc_time=_format_utc(obs.epoch_start_utc, ev.virtual_tick),
                    source=ev.payload.source,
                    currency=ev.payload.currency,
                    delta=ev.payload.delta,
                    balance_after=ev.payload.balance_after,
                    is_highlighted=ev.event_id in highlight_ids,
                    flag=flag,
                )
            )
        return items

    cases: list[RewardReviewCase] = []
    seen_pairs: set[tuple[str, str]] = set()

    # 1. Log-only duplicates (same transaction_id transport retries for positive rewards)
    by_tx: dict[str, list[CurrencyChangedEvent]] = defaultdict(list)
    for ev in in_window:
        if ev.payload.delta > 0:
            by_tx[ev.payload.transaction_id].append(ev)

    for tx_id, evs in by_tx.items():
        if len(evs) < 2:
            continue
        left, right = evs[0], evs[1]
        pair = (left.event_id, right.event_id)
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        gap = right.virtual_tick - left.virtual_tick
        wallet = (left.user_id, left.payload.currency)
        same_bal = abs(left.payload.balance_after - right.payload.balance_after) < 1e-6
        cases.append(
            RewardReviewCase(
                case_id=_case_id(report.report_id, left.event_id, right.event_id),
                report_id=report.report_id,
                suggested_classification="log_duplicate_only",
                classification_reason=(
                    f"동일 transaction_id({tx_id})가 {gap}초 간격으로 재전송되었고 "
                    + (
                        "두 로그의 거래 후 잔액이 동일해 실제 지급은 1회로 추정됩니다."
                        if same_bal
                        else "잔액 변동 여부를 원장과 대조해야 합니다."
                    )
                ),
                user_id=left.user_id,
                source=left.payload.source,
                currency=left.payload.currency,
                amount=left.payload.delta,
                tick_gap_seconds=gap,
                same_transaction_id=True,
                balance_assessment=(
                    "잔액 1회만 증가 (동일 balance_after)"
                    if same_bal
                    else "잔액 변동 상이 (추가 확인 필요)"
                ),
                left_tx=_to_tx_detail(left),
                right_tx=_to_tx_detail(right),
                timeline=_build_timeline(wallet, {left.event_id, right.event_id}),
            )
        )

    # 2. Same user + currency + source + positive delta pairs (deduped by transaction_id)
    by_reward_key: dict[tuple[str, str, str, float], list[CurrencyChangedEvent]] = (
        defaultdict(list)
    )
    seen_tx_positive: set[str] = set()
    for ev in in_window:
        if ev.payload.delta <= 0:
            continue
        if ev.payload.transaction_id in seen_tx_positive:
            continue
        seen_tx_positive.add(ev.payload.transaction_id)
        by_reward_key[
            (ev.user_id, ev.payload.currency, ev.payload.source, ev.payload.delta)
        ].append(ev)

    for (user_id, currency, source, amount), evs in by_reward_key.items():
        if len(evs) < 2:
            continue
        for idx in range(len(evs) - 1):
            left, right = evs[idx], evs[idx + 1]
            pair = (left.event_id, right.event_id)
            if pair in seen_pairs:
                continue
            gap = right.virtual_tick - left.virtual_tick
            if gap > NORMAL_COMPARISON_MAX_GAP_SECONDS:
                continue
            seen_pairs.add(pair)

            left_before = balance_before_map.get(left.event_id)
            right_before = balance_before_map.get(right.event_id)
            has_mismatch = (
                left.event_id in mismatch_eids or right.event_id in mismatch_eids
            )
            wallet = (user_id, currency)

            suggested: RewardVerdict
            if has_mismatch or left_before is None:
                suggested = "insufficient_record"
                reason = (
                    "선행 거래 기록이 없거나 거래 전후 잔액(balance_after)이 기대값과 일치하지 않아 "
                    "누락된 원장 기록 확인 전에는 중복 지급 여부를 단정할 수 없습니다."
                )
                bal_note = (
                    "잔액 불일치 또는 직전 잔액 기록 누락"
                    if has_mismatch
                    else "직전 잔액 기록 없음 (초기 잔액 미확인)"
                )
            elif gap <= BUSINESS_DUP_WINDOW_SECONDS:
                suggested = "actual_duplicate_grant"
                expected_double = round(left.payload.balance_after + right.payload.delta, 6)
                is_double_added = abs(right.payload.balance_after - expected_double) < 1e-6
                reason = (
                    f"서로 다른 transaction_id로 {gap}초 이내 동일 보상({amount})이 2회 기록되었으며 "
                    + (
                        f"잔액이 {left_before:g} → {left.payload.balance_after:g} → {right.payload.balance_after:g}으로 실제 2회 누적되었습니다."
                        if is_double_added
                        else "잔액 변화를 추가 확인해야 합니다."
                    )
                )
                bal_note = (
                    "잔액 실제 2회 누적 증가"
                    if is_double_added
                    else "단시간 재지급 (잔액 변동 확인 필요)"
                )
            else:
                suggested = "normal_grant"
                hours = round(gap / 3600.0, 1)
                reason = (
                    f"동일 출처({source}) 보상이지만 서로 다른 transaction_id로 약 {hours}시간({gap}초) 간격을 두고 "
                    f"정상 누적되었습니다(직전 잔액 {right_before:g} → {right.payload.balance_after:g})."
                )
                bal_note = "별개 시점 정상 누적"

            # Avoid flooding normal daily datasets unless it's a real issue or a same-day multi-grant
            if suggested == "normal_grant" and gap >= 72000:
                # 20h+ apart is ordinary next-day daily quest; skip unless <= 18h same-day pair
                continue

            cases.append(
                RewardReviewCase(
                    case_id=_case_id(report.report_id, left.event_id, right.event_id),
                    report_id=report.report_id,
                    suggested_classification=suggested,
                    classification_reason=reason,
                    user_id=user_id,
                    source=source,
                    currency=currency,
                    amount=amount,
                    tick_gap_seconds=gap,
                    same_transaction_id=(
                        left.payload.transaction_id == right.payload.transaction_id
                    ),
                    balance_assessment=bal_note,
                    left_tx=_to_tx_detail(left),
                    right_tx=_to_tx_detail(right),
                    timeline=_build_timeline(wallet, {left.event_id, right.event_id}),
                )
            )

    order = {
        "actual_duplicate_grant": 0,
        "insufficient_record": 1,
        "log_duplicate_only": 2,
        "normal_grant": 3,
    }
    cases.sort(key=lambda c: (order[c.suggested_classification], c.left_tx.virtual_tick))
    return cases
