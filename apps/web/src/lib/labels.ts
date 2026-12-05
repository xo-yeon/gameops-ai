import type { AnomalyCandidate, ReportStatus } from "@/types/gameops";

export const STATUS_META: Record<
  ReportStatus,
  { label: string; shortLabel: string; badgeClass: string; iconLabel: string }
> = {
  normal: {
    label: "정상 (특이사항 없음)",
    shortLabel: "정상",
    badgeClass: "bg-emerald-100 text-emerald-800 border-emerald-200",
    iconLabel: "✓",
  },
  review_needed: {
    label: "검토 필요",
    shortLabel: "검토 필요",
    badgeClass: "bg-amber-100 text-amber-900 border-amber-300",
    iconLabel: "!",
  },
  insufficient_data: {
    label: "자료 부족",
    shortLabel: "자료 부족",
    badgeClass: "bg-slate-200 text-slate-800 border-slate-300",
    iconLabel: "?",
  },
};

export const SEVERITY_META: Record<
  AnomalyCandidate["severity"],
  { label: string; rank: number; badgeClass: string; symbol: string }
> = {
  high: {
    label: "높음",
    rank: 0,
    badgeClass: "bg-rose-100 text-rose-800 border-rose-200",
    symbol: "▲",
  },
  medium: {
    label: "보통",
    rank: 1,
    badgeClass: "bg-amber-100 text-amber-900 border-amber-200",
    symbol: "●",
  },
  info: {
    label: "참고",
    rank: 2,
    badgeClass: "bg-slate-100 text-slate-700 border-slate-200",
    symbol: "i",
  },
};

export const CATEGORY_LABELS: Record<AnomalyCandidate["category"], string> = {
  activity_drop: "접속(DAU) 감소",
  currency_supply_surge: "재화 공급 급증",
  supply_concentration: "상위 유저 공급 집중",
  sink_ratio_drop: "재화 소비 비중 하락",
  business_reward_duplicate: "보상 중복 지급 의심",
  ledger_balance_mismatch: "잔액 기록 불일치",
  insufficient_data: "관측 일수 부족",
};

export function sortCandidatesByPriority(
  candidates: AnomalyCandidate[]
): AnomalyCandidate[] {
  return [...candidates].sort((a, b) => {
    const ra = SEVERITY_META[a.severity]?.rank ?? 9;
    const rb = SEVERITY_META[b.severity]?.rank ?? 9;
    if (ra !== rb) return ra - rb;
    return b.evidence_event_ids.length - a.evidence_event_ids.length;
  });
}
