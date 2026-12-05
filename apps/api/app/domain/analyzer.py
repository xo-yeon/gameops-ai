from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.schemas.observation import (
    CurrencyChangedEvent,
    ObservationEvent,
    ObservationInput,
)
from app.schemas.report import (
    AnomalyCandidate,
    BusinessRewardDuplicate,
    DailyAnnotation,
    DailyMetric,
    DataQualityReport,
    LedgerBalanceMismatch,
    ObservationWindow,
    ReviewReport,
    TransportRetryDuplicate,
)

SECONDS_PER_DAY = 86400
BUSINESS_DUP_WINDOW_SECONDS = 60

METRIC_DEFINITIONS: dict[str, str] = {
    "dau": "UTC 날짜별 고유 활동 사용자 수(session_started 또는 유효 currency_changed가 1건 이상 관측된 고유 user_id). 세션 수나 코호트 리텐션과 다릅니다.",
    "session_count": "해당 UTC 날짜에 관측된 session_started 이벤트 수.",
    "currency_supply": "전송 재시도 중복(동일 transaction_id)을 제외한 양수 delta 재화 공급 합계.",
    "currency_sink": "전송 재시도 중복을 제외한 음수 delta 재화 소비(절댓값) 합계.",
    "net_currency_delta": "일별 재화 순변화량 (currency_supply - currency_sink).",
    "supply_per_active_user": "해당 UTC 날짜의 1인당 평균 재화 공급량 (currency_supply / dau).",
    "top1_user_supply_share": "해당 UTC 날짜 전체 재화 공급 중 최다 수급 1인(top1_user_id)이 차지하는 비중 (0~1).",
    "is_partial": "관측 종료 시각(until_tick)이 24시간(86400초) 경계에 미달한 부분 일자 여부. 기준선 대비 이상 후보 비교에서 제외됩니다.",
}

LIMITATIONS: list[str] = [
    "활동 감소 후보는 UTC DAU 관측 변화일 뿐 코호트 리텐션 수치나 이탈 원인의 증명이 아닙니다.",
    "재화 공급 증가 또는 집중도 상승은 가격 인플레이션이나 어뷰징의 최종 확정이 아니며 추가 로그·밸런스 확인이 필요합니다.",
    "관측 데이터 재생 및 분석은 실제 게임 지갑·원장 상태를 변경하지 않으며 자동 복구를 수행하지 않습니다.",
    "패치·점검·이벤트 주석(annotations)은 시간적 동시 발생 참고 정보이며 인과관계를 증명하지 않습니다.",
]


def _canonical_sha256(obs: ObservationInput) -> str:
    canonical = json.dumps(
        obs.model_dump(mode="json", exclude_none=True),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _utc_date_label(epoch_start_utc: str | None, day_index: int) -> str:
    if not epoch_start_utc:
        return f"UTC_DAY_{day_index:02d}"
    base = datetime.strptime(epoch_start_utc, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=timezone.utc
    )
    return (base + timedelta(days=day_index)).strftime("%Y-%m-%d")


def _safe_mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def analyze_observation(
    obs: ObservationInput,
    *,
    engine_version: str = "gameops-engine-0.1.0",
    generated_at_utc: str | None = None,
) -> ReviewReport:
    input_sha256 = _canonical_sha256(obs)
    report_hash = hashlib.sha256(
        f"{engine_version}:{input_sha256}".encode("utf-8")
    ).hexdigest()
    report_id = f"RPT-{report_hash[:12].upper()}"
    now_iso = generated_at_utc or datetime.now(timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )

    completed_utc_days = obs.until_tick // SECONDS_PER_DAY
    has_partial_day = (obs.until_tick % SECONDS_PER_DAY) != 0
    total_days = completed_utc_days + (1 if has_partial_day else 0)
    partial_day_utc = (
        _utc_date_label(obs.epoch_start_utc, completed_utc_days)
        if has_partial_day
        else None
    )

    sorted_events = sorted(
        obs.events, key=lambda e: (e.virtual_tick, e.event_id)
    )

    out_of_window_events: list[str] = []
    in_window_events = []
    for ev in sorted_events:
        if ev.virtual_tick > obs.until_tick:
            out_of_window_events.append(ev.event_id)
        else:
            in_window_events.append(ev)

    # 1. Deduplicate transport retries & detect business duplicates and ledger drift
    tx_groups: dict[str, list[str]] = defaultdict(list)
    transport_retry_dups: list[TransportRetryDuplicate] = []
    business_reward_dups: list[BusinessRewardDuplicate] = []
    ledger_mismatches: list[LedgerBalanceMismatch] = []

    deduped_events = []
    seen_tx: dict[str, CurrencyChangedEvent] = {}
    last_balance_by_wallet: dict[tuple[str, str], tuple[float, str]] = {}
    last_positive_reward: dict[tuple[str, str, str, float], CurrencyChangedEvent] = {}

    for ev in in_window_events:
        if ev.event_type == "currency_changed":
            tx_id = ev.payload.transaction_id
            tx_groups[tx_id].append(ev.event_id)
            if tx_id in seen_tx:
                # Transport retry duplicate: exclude from ledger & aggregate sums
                continue
            seen_tx[tx_id] = ev

            wallet_key = (ev.user_id, ev.payload.currency)
            if wallet_key in last_balance_by_wallet:
                prev_bal, prev_eid = last_balance_by_wallet[wallet_key]
                expected_bal = round(prev_bal + ev.payload.delta, 6)
                observed_bal = round(ev.payload.balance_after, 6)
                if abs(expected_bal - observed_bal) > 1e-6:
                    ledger_mismatches.append(
                        LedgerBalanceMismatch(
                            user_id=ev.user_id,
                            currency=ev.payload.currency,
                            event_id=ev.event_id,
                            previous_event_id=prev_eid,
                            expected_balance=expected_bal,
                            observed_balance=observed_bal,
                        )
                    )
            last_balance_by_wallet[wallet_key] = (ev.payload.balance_after, ev.event_id)

            if ev.payload.delta > 0:
                reward_key = (
                    ev.user_id,
                    ev.payload.currency,
                    ev.payload.source,
                    ev.payload.delta,
                )
                prev_reward = last_positive_reward.get(reward_key)
                if prev_reward is not None:
                    gap = ev.virtual_tick - prev_reward.virtual_tick
                    if 0 <= gap <= BUSINESS_DUP_WINDOW_SECONDS:
                        business_reward_dups.append(
                            BusinessRewardDuplicate(
                                user_id=ev.user_id,
                                source=ev.payload.source,
                                delta=ev.payload.delta,
                                event_ids=[prev_reward.event_id, ev.event_id],
                                transaction_ids=[
                                    prev_reward.payload.transaction_id,
                                    ev.payload.transaction_id,
                                ],
                                tick_gap_seconds=gap,
                            )
                        )
                last_positive_reward[reward_key] = ev

        deduped_events.append(ev)

    for tx_id, eids in tx_groups.items():
        if len(eids) > 1:
            transport_retry_dups.append(
                TransportRetryDuplicate(
                    transaction_id=tx_id,
                    event_ids=eids,
                    reason="동일 transaction_id 재전송으로 판단하여 최초 1건만 집계에 반영했습니다.",
                )
            )

    # 2. Aggregate daily UTC metrics
    annotations_by_day: dict[int, list[DailyAnnotation]] = defaultdict(list)
    for ann in sorted(obs.annotations, key=lambda a: (a.virtual_tick, a.annotation_id)):
        if ann.virtual_tick <= obs.until_tick:
            day_idx = ann.virtual_tick // SECONDS_PER_DAY
            annotations_by_day[day_idx].append(
                DailyAnnotation(
                    annotation_id=ann.annotation_id,
                    type=ann.type,
                    virtual_tick=ann.virtual_tick,
                    label=ann.label,
                    game_version=ann.game_version,
                )
            )

    active_users_by_day: dict[int, set[str]] = defaultdict(set)
    sessions_by_day: dict[int, int] = defaultdict(int)
    supply_by_day: dict[int, float] = defaultdict(float)
    sink_by_day: dict[int, float] = defaultdict(float)
    user_supply_by_day: dict[int, dict[str, float]] = defaultdict(
        lambda: defaultdict(float)
    )
    versions_by_day: dict[int, set[str]] = defaultdict(set)
    events_by_day: dict[int, list] = defaultdict(list)

    for ev in deduped_events:
        day_idx = ev.virtual_tick // SECONDS_PER_DAY
        active_users_by_day[day_idx].add(ev.user_id)
        versions_by_day[day_idx].add(ev.game_version)
        events_by_day[day_idx].append(ev)
        if ev.event_type == "session_started":
            sessions_by_day[day_idx] += 1
        elif ev.event_type == "currency_changed":
            delta = ev.payload.delta
            if delta > 0:
                supply_by_day[day_idx] += delta
                user_supply_by_day[day_idx][ev.user_id] += delta
            elif delta < 0:
                sink_by_day[day_idx] += abs(delta)

    daily_metrics: list[DailyMetric] = []
    for day_idx in range(total_days):
        dau = len(active_users_by_day[day_idx])
        supply = round(supply_by_day[day_idx], 4)
        sink = round(sink_by_day[day_idx], 4)
        net = round(supply - sink, 4)
        supply_per_user = round(supply / dau, 4) if dau > 0 else 0.0
        top1_user_id: str | None = None
        top1_share = 0.0
        if supply > 0 and user_supply_by_day[day_idx]:
            top1_user_id, top1_amt = max(
                user_supply_by_day[day_idx].items(), key=lambda kv: (kv[1], kv[0])
            )
            top1_share = round(min(1.0, top1_amt / supply), 4)

        daily_metrics.append(
            DailyMetric(
                day_index=day_idx,
                utc_date=_utc_date_label(obs.epoch_start_utc, day_idx),
                is_partial=(has_partial_day and day_idx == completed_utc_days),
                dau=dau,
                session_count=sessions_by_day[day_idx],
                currency_supply=supply,
                currency_sink=sink,
                net_currency_delta=net,
                supply_per_active_user=supply_per_user,
                top1_user_supply_share=top1_share,
                top1_user_id=top1_user_id,
                game_versions=sorted(versions_by_day[day_idx]),
                annotations=annotations_by_day[day_idx],
            )
        )

    # 3. Deterministic anomaly & data quality candidate detection
    candidates: list[AnomalyCandidate] = []
    cand_seq = 1

    def next_cand_id() -> str:
        nonlocal cand_seq
        cid = f"CAND-{cand_seq:03d}"
        cand_seq += 1
        return cid

    completed_metrics = [m for m in daily_metrics if not m.is_partial]

    def _context_labels(days: list[DailyMetric]) -> list[str]:
        labels: list[str] = []
        for m in days:
            for a in m.annotations:
                ver_tag = f" ({a.game_version})" if a.game_version else ""
                labels.append(f"{m.utc_date} [{a.type}] {a.label}{ver_tag}")
        return labels

    is_insufficient = len(completed_metrics) < 4 or len(deduped_events) == 0

    if is_insufficient:
        evidence = [ev.event_id for ev in deduped_events[:20]]
        candidates.append(
            AnomalyCandidate(
                candidate_id=next_cand_id(),
                category="insufficient_data",
                severity="info",
                title="완료된 UTC 관측 일수 부족으로 기준선 비교 불가",
                summary=(
                    f"완료된 UTC 일수가 {len(completed_metrics)}일(부분 일자 제외)로 "
                    "기준 기간 대비 최근 기간 비교(최소 완료 4일 필요)를 수행할 수 없습니다."
                ),
                baseline_value="최소 완료 4일 필요",
                recent_value=f"완료 {len(completed_metrics)}일",
                evidence_event_ids=evidence,
                temporal_context=_context_labels(daily_metrics),
                uncertainty="관측 기간이 짧아 정상 여부나 이상 후보를 판단할 수 없습니다.",
                recommended_checks=[
                    "최소 4일 이상(권장 6~7일)의 완료된 UTC 관측 데이터를 확보한 뒤 재분석하세요.",
                    "부분 일자(partial day)가 기준선과 섞이지 않도록 UTC 자정 경계를 확인하세요.",
                ],
            )
        )
    else:
        win = min(3, len(completed_metrics) // 2)
        baseline_days = completed_metrics[:win]
        recent_days = completed_metrics[-win:]
        transition_and_recent = completed_metrics[win:]
        recent_context = _context_labels(transition_and_recent)

        base_dau = round(_safe_mean([float(m.dau) for m in baseline_days]), 2)
        rec_dau = round(_safe_mean([float(m.dau) for m in recent_days]), 2)
        if base_dau > 0 and rec_dau <= base_dau * 0.7:
            pct_drop = round((1.0 - rec_dau / base_dau) * 100.0, 1)
            ev_ids = [
                ev.event_id
                for m in recent_days
                for ev in events_by_day[m.day_index]
                if ev.event_type == "session_started"
            ]
            candidates.append(
                AnomalyCandidate(
                    candidate_id=next_cand_id(),
                    category="activity_drop",
                    severity="high" if pct_drop >= 50.0 else "medium",
                    title=f"UTC 일별 활동 사용자(DAU) {pct_drop}% 감소 후보",
                    summary=(
                        f"기준 완료 {win}일 평균 DAU {base_dau}명에서 최근 완료 {win}일 평균 "
                        f"{rec_dau}명으로 감소했습니다."
                    ),
                    baseline_value=base_dau,
                    recent_value=rec_dau,
                    evidence_event_ids=ev_ids,
                    temporal_context=recent_context,
                    uncertainty="UTC DAU 관측 감소 후보일 뿐 코호트 리텐션 하락이나 이탈 원인 증명이 아닙니다.",
                    recommended_checks=[
                        "클라이언트 로그인 오류·패치 업데이트 실패·세션 수집 누락 여부를 먼저 확인하세요.",
                        "특정 게임 버전(game_version)이나 세그먼트에 감소가 집중되었는지 교차 점검하세요.",
                    ],
                )
            )

        base_sup_per_user = round(
            _safe_mean([m.supply_per_active_user for m in baseline_days]), 2
        )
        rec_sup_per_user = round(
            _safe_mean([m.supply_per_active_user for m in recent_days]), 2
        )
        if base_sup_per_user > 0 and rec_sup_per_user >= base_sup_per_user * 1.8:
            ratio = round(rec_sup_per_user / base_sup_per_user, 2)
            ev_ids = [
                ev.event_id
                for m in recent_days
                for ev in events_by_day[m.day_index]
                if ev.event_type == "currency_changed" and ev.payload.delta > 0
            ]
            candidates.append(
                AnomalyCandidate(
                    candidate_id=next_cand_id(),
                    category="currency_supply_surge",
                    severity="high" if ratio >= 3.0 else "medium",
                    title=f"1인당 일일 재화 공급량 {ratio}배 급증 후보",
                    summary=(
                        f"기준 완료 {win}일 평균 1인당 공급 {base_sup_per_user}에서 "
                        f"최근 완료 {win}일 평균 {rec_sup_per_user}로 증가했습니다."
                    ),
                    baseline_value=base_sup_per_user,
                    recent_value=rec_sup_per_user,
                    evidence_event_ids=ev_ids,
                    temporal_context=recent_context,
                    uncertainty="재화 공급 관측 증가 후보이며 게임 내 가격 인플레이션이나 밸런스 붕괴의 직접 증명이 아닙니다.",
                    recommended_checks=[
                        "퀘스트·이벤트 보상 테이블 변경(패치 노트) 여부를 확인하세요.",
                        "소수 계정의 반복 수급인지 전체 유저 대상 공급 증가인지 집중도 지표와 함께 확인하세요.",
                    ],
                )
            )

        base_top1 = round(
            _safe_mean([m.top1_user_supply_share for m in baseline_days]), 4
        )
        rec_top1 = round(
            _safe_mean([m.top1_user_supply_share for m in recent_days]), 4
        )
        if rec_top1 >= 0.6 and (rec_top1 - base_top1 >= 0.25 or rec_top1 >= 0.85):
            concentrated_users = sorted(
                {m.top1_user_id for m in recent_days if m.top1_user_id}
            )
            ev_ids = [
                ev.event_id
                for m in recent_days
                for ev in events_by_day[m.day_index]
                if ev.event_type == "currency_changed"
                and ev.payload.delta > 0
                and ev.user_id == m.top1_user_id
            ]
            candidates.append(
                AnomalyCandidate(
                    candidate_id=next_cand_id(),
                    category="supply_concentration",
                    severity="high" if rec_top1 >= 0.8 else "medium",
                    title=f"소수 계정({', '.join(concentrated_users)}) 재화 공급 집중 ({round(rec_top1 * 100, 1)}%)",
                    summary=(
                        f"최근 완료 {win}일 동안 전체 재화 공급의 평균 {round(rec_top1 * 100, 1)}%가 "
                        f"상위 1인({', '.join(concentrated_users)})에 집중되었습니다 (기준 기간 {round(base_top1 * 100, 1)}%)."
                    ),
                    baseline_value=base_top1,
                    recent_value=rec_top1,
                    evidence_event_ids=ev_ids,
                    temporal_context=recent_context,
                    uncertainty="소수 계정 집중은 활동 유저 수 축소(모수 감소) 또는 특정 계정의 반복 수급 모두에서 발생할 수 있습니다.",
                    recommended_checks=[
                        f"집중 대상 계정({', '.join(concentrated_users)})의 source별 보상 내역과 거래 간격을 검토하세요.",
                        "DAU 감소로 인한 분모 축소 효과와 실제 수급량 증가를 분리해 확인하세요.",
                    ],
                )
            )

        base_supply_sum = sum(m.currency_supply for m in baseline_days)
        base_sink_sum = sum(m.currency_sink for m in baseline_days)
        rec_supply_sum = sum(m.currency_supply for m in recent_days)
        rec_sink_sum = sum(m.currency_sink for m in recent_days)
        base_sink_ratio = (
            round(base_sink_sum / base_supply_sum, 4) if base_supply_sum > 0 else 0.0
        )
        rec_sink_ratio = (
            round(rec_sink_sum / rec_supply_sum, 4) if rec_supply_sum > 0 else 0.0
        )
        if base_sink_ratio >= 0.2 and rec_sink_ratio <= base_sink_ratio * 0.5:
            ev_ids = [
                ev.event_id
                for m in recent_days
                for ev in events_by_day[m.day_index]
                if ev.event_type == "currency_changed"
            ]
            candidates.append(
                AnomalyCandidate(
                    candidate_id=next_cand_id(),
                    category="sink_ratio_drop",
                    severity="medium",
                    title="재화 소비(Sink)/공급(Supply) 비율 급감 후보",
                    summary=(
                        f"기준 기간 Sink/Supply 비율 {round(base_sink_ratio * 100, 1)}%에서 "
                        f"최근 기간 {round(rec_sink_ratio * 100, 1)}%로 하락했습니다."
                    ),
                    baseline_value=base_sink_ratio,
                    recent_value=rec_sink_ratio,
                    evidence_event_ids=ev_ids,
                    temporal_context=recent_context,
                    uncertainty="소비처 감소, 상점 오류, 혹은 단기 재화 비축(이벤트 대기) 등 다양한 원인이 가능합니다.",
                    recommended_checks=[
                        "상점 구매·강화 등 주요 sink 경로의 오류 로그나 판매 중단 여부를 확인하세요.",
                    ],
                )
            )

    # Data quality anomaly candidates (applicable regardless of baseline window)
    if business_reward_dups:
        ev_ids = [eid for dup in business_reward_dups for eid in dup.event_ids]
        first = business_reward_dups[0]
        candidates.append(
            AnomalyCandidate(
                candidate_id=next_cand_id(),
                category="business_reward_duplicate",
                severity="high",
                title=f"서로 다른 거래 ID의 단시간 업무 보상 중복 의심 ({len(business_reward_dups)}건)",
                summary=(
                    f"사용자 {first.user_id}에게 '{first.source}' 보상({first.delta})이 서로 다른 "
                    f"transaction_id({', '.join(first.transaction_ids)})로 {first.tick_gap_seconds}초 간격 내 중복 지급되었습니다."
                ),
                baseline_value="중복 0건 기대",
                recent_value=f"{len(business_reward_dups)}건 관측",
                evidence_event_ids=ev_ids,
                temporal_context=_context_labels(daily_metrics),
                uncertainty="전송 재시도(동일 transaction_id)가 아닌 별개 거래로 기록되었으나, 의도된 연속 클리어 보상일 가능성도 배제할 수 없습니다.",
                recommended_checks=[
                    "보상 지급 API의 멱등성 키(idempotency key) 및 퀘스트 완료 상태 잠금 처리를 점검하세요.",
                    "전송 재시도 중복(transport_retry_duplicates)과 혼동하지 말고 서버 지급 로그를 대조하세요.",
                ],
            )
        )

    if ledger_mismatches:
        ev_ids = []
        for m in ledger_mismatches:
            ev_ids.extend([m.previous_event_id, m.event_id])
        first_m = ledger_mismatches[0]
        candidates.append(
            AnomalyCandidate(
                candidate_id=next_cand_id(),
                category="ledger_balance_mismatch",
                severity="high",
                title=f"원장 잔액(balance_after) 정합성 불일치 ({len(ledger_mismatches)}건)",
                summary=(
                    f"사용자 {first_m.user_id}({first_m.currency})의 이벤트 {first_m.event_id}에서 "
                    f"기대 잔액 {first_m.expected_balance} 대비 관측 잔액 {first_m.observed_balance}가 불일치합니다."
                ),
                baseline_value=first_m.expected_balance,
                recent_value=first_m.observed_balance,
                evidence_event_ids=ev_ids,
                temporal_context=_context_labels(daily_metrics),
                uncertainty="중간 거래 이벤트 누락, 비동기 이벤트 순서 역전, 또는 별도 수동/관리자 지급 경로가 원인일 수 있습니다.",
                recommended_checks=[
                    "누락된 currency_changed 이벤트나 수집 파이프라인 드롭 여부를 확인하세요.",
                    "관측 재생은 지갑 원장을 수정하지 않으므로 운영 DB 원장과 읽기 전용으로 대조하세요.",
                ],
            )
        )

    if is_insufficient:
        status = "insufficient_data"
    elif candidates:
        status = "review_needed"
    else:
        status = "normal"

    return ReviewReport(
        schema_version="gameops-review-report-1",
        report_id=report_id,
        generated_at_utc=now_iso,
        engine_version=engine_version,
        input_sha256=input_sha256,
        input_source=obs.source,
        dataset_label=obs.dataset_label,
        epoch_start_utc=obs.epoch_start_utc,
        status=status,
        observation_window=ObservationWindow(
            until_tick=obs.until_tick,
            completed_utc_days=completed_utc_days,
            has_partial_day=has_partial_day,
            partial_day_utc=partial_day_utc,
            total_events=len(obs.events),
            deduped_events=len(deduped_events),
        ),
        metric_definitions=METRIC_DEFINITIONS,
        daily_metrics=daily_metrics,
        data_quality=DataQualityReport(
            transport_retry_duplicates=transport_retry_dups,
            business_reward_duplicates=business_reward_dups,
            ledger_balance_mismatches=ledger_mismatches,
            out_of_window_events=out_of_window_events,
        ),
        anomaly_candidates=candidates,
        limitations=LIMITATIONS,
    )


def extract_cited_events(
    obs: ObservationInput, report: ReviewReport
) -> list[ObservationEvent]:
    cited_ids = set(report.data_quality.out_of_window_events)
    for cand in report.anomaly_candidates:
        cited_ids.update(cand.evidence_event_ids)
    for dup in report.data_quality.transport_retry_duplicates:
        cited_ids.update(dup.event_ids)
    for bdup in report.data_quality.business_reward_duplicates:
        cited_ids.update(bdup.event_ids)
    for mismatch in report.data_quality.ledger_balance_mismatches:
        cited_ids.add(mismatch.event_id)
        cited_ids.add(mismatch.previous_event_id)

    matched = [ev for ev in obs.events if ev.event_id in cited_ids]
    return sorted(matched, key=lambda e: (e.virtual_tick, e.event_id))
