"use client";

import {
  AlertCircle,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Coins,
  Download,
  Edit3,
  FileText,
  Lock,
  Play,
  RefreshCw,
  Send,
  ShieldAlert,
  ShieldCheck,
  Sliders,
  Sparkles,
  User,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  applyOpsRun,
  createOpsRun,
  fetchOpsPolicy,
  fetchOpsRunDetail,
  fetchOpsRuns,
  fetchTrendSources,
  getOpsRunExportUrl,
  saveOpsRunDraft,
  simulateOpsRunRewards,
  submitOpsRunDecision,
} from "@/lib/api";
import type {
  OpsDraftContent,
  OpsPolicy,
  OpsRunDetailResponse,
  OpsRunStatus,
  OpsRunSummaryItem,
  OpsSimulateResponse,
  RewardGrantItem,
  TrendSourcesResponse,
} from "@/types/gameops";

const EVENT_KIND_KO: Record<string, string> = {
  login_bonus: "출석 보너스 (login_bonus)",
  double_reward: "보상 배율 증가 (double_reward)",
  comeback: "복귀 유저 지원 (comeback)",
  compensation: "보상·감사 지급 (compensation)",
  stage_challenge: "스테이지 도전 지원 (stage_challenge)",
};

const STATUS_META: Record<
  OpsRunStatus,
  { label: string; badgeClass: string }
> = {
  collecting: { label: "근거 수집 중", badgeClass: "bg-slate-100 text-slate-700" },
  drafting: { label: "AI 초안 작성", badgeClass: "bg-indigo-100 text-indigo-800" },
  validating: { label: "정책 검증 중", badgeClass: "bg-blue-100 text-blue-800" },
  needs_human_edit: {
    label: "사람 수정 필요",
    badgeClass: "bg-amber-100 text-amber-900",
  },
  awaiting_approval: {
    label: "승인 대기 (interrupt)",
    badgeClass: "bg-violet-100 text-violet-900",
  },
  approved: {
    label: "승인됨 (반영 가능)",
    badgeClass: "bg-emerald-100 text-emerald-900",
  },
  rejected: { label: "반려 종료", badgeClass: "bg-rose-100 text-rose-800" },
  applying: { label: "모의 반영 중", badgeClass: "bg-blue-100 text-blue-900" },
  applied: { label: "반영 완료", badgeClass: "bg-emerald-600 text-white" },
  apply_failed: { label: "반영 실패", badgeClass: "bg-rose-600 text-white" },
};

const STEP_META: Record<string, { label: string; isAi: boolean }> = {
  collect_context: { label: "근거 수집 (코드)", isAi: false },
  draft: { label: "초안 작성 (AI)", isAi: true },
  validate: { label: "정책 검증 (코드)", isAi: false },
  rewrite: { label: "위반 재작성 (AI)", isAi: true },
  compute_rewards: { label: "보상 계산 (코드)", isAi: false },
  render_docs: { label: "문서 2종 생성 (AI+코드)", isAi: true },
  apply: { label: "모의 운영 반영 (코드)", isAi: false },
};

export default function PlanPage() {
  const [policy, setPolicy] = useState<OpsPolicy | null>(null);
  const [sources, setSources] = useState<TrendSourcesResponse | null>(null);
  const [runs, setRuns] = useState<OpsRunSummaryItem[]>([]);
  const [activeRun, setActiveRun] = useState<OpsRunDetailResponse | null>(null);

  // Request form state
  const [eventKind, setEventKind] = useState("login_bonus");
  const [segment, setSegment] = useState("all");
  const [startDay, setStartDay] = useState(20);
  const [durationDays, setDurationDays] = useState(7);
  const [perUserCap, setPerUserCap] = useState<string>("600");
  const [totalCap, setTotalCap] = useState<string>("3000000");
  const [sourceKey, setSourceKey] = useState("synthetic:eval_activity_drop");
  const [goalMemo, setGoalMemo] = useState(
    "최근 접속 감소를 완화하기 위한 출석 보너스 이벤트 기획"
  );

  // Preview tabs & interactive controls
  const [docTab, setDocTab] = useState<"plan" | "notice">("plan");
  const [simRewards, setSimRewards] = useState<Record<string, number>>({});
  const [simTargetUsers, setSimTargetUsers] = useState<number>(100);
  const [simResult, setSimResult] = useState<OpsSimulateResponse | null>(null);
  const [simLoading, setSimLoading] = useState(false);

  // Human edit form (for needs_human_edit or direct draft tweak)
  const [editBg, setEditBg] = useState("");
  const [editCond, setEditCond] = useState("");
  const [editCheck, setEditCheck] = useState("");
  const [editNote, setEditNote] = useState("보상 수량 조정 및 수동 검토");

  // Decision / apply form
  const [actorLabel, setActorLabel] = useState("liveops-lead");
  const [decisionNote, setDecisionNote] = useState("");

  // Busy & message state
  const [loadingInit, setLoadingInit] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Stale-response guards
  const runReqIdRef = useRef(0);
  const simReqIdRef = useRef(0);
  const policyRef = useRef<OpsPolicy | null>(null);

  const parseSourceKey = (
    key: string
  ): { source_type: "synthetic" | "datalab"; source_id: string } => {
    const idx = key.indexOf(":");
    const st = key.slice(0, idx) === "datalab" ? "datalab" : "synthetic";
    return { source_type: st, source_id: key.slice(idx + 1) };
  };

  const syncControlsFromRun = useCallback(
    (run: OpsRunDetailResponse, pol: OpsPolicy | null) => {
      const latestDraft =
        run.drafts.length > 0 ? run.drafts[run.drafts.length - 1] : null;
      const nextRewards: Record<string, number> = {};
      for (const item of pol?.items ?? []) {
        nextRewards[item.item_id] = 0;
      }
      if (latestDraft) {
        for (const r of latestDraft.content.config.rewards) {
          nextRewards[r.item_id] = r.qty_per_user;
        }
        setEditBg(latestDraft.content.plan.background);
        setEditCond(latestDraft.content.plan.participation_condition);
        setEditCheck(latestDraft.content.plan.success_check_plan);
      } else {
        if (pol && pol.items.length > 0) {
          nextRewards[pol.items[0].item_id] = 100;
        }
        setEditBg(
          "{period} 기간 {segment_label} 대상으로 {dau_latest} 추이를 고려한 이벤트를 운영합니다."
        );
        setEditCond("이벤트 기간 중 접속하여 지정 미션을 달성하면 보상을 수령합니다.");
        setEditCheck("{dau_latest}와 {dau_avg_7d} 추이를 비교하되 인과로 단정하지 않습니다.");
      }
      setSimRewards(nextRewards);
      const est =
        run.reward_table?.estimated_target_users ??
        Math.max(10, Math.round(run.context?.baseline_dau ?? 100));
      setSimTargetUsers(est);
      setSimResult(null);
    },
    []
  );

  const loadRunDetail = useCallback(
    async (runId: string, polOverride?: OpsPolicy | null) => {
      const reqId = ++runReqIdRef.current;
      setError(null);
      try {
        const detail = await fetchOpsRunDetail(runId);
        if (reqId !== runReqIdRef.current) return;
        setActiveRun(detail);
        syncControlsFromRun(detail, polOverride ?? policyRef.current);
      } catch (err) {
        if (reqId !== runReqIdRef.current) return;
        setError(
          err instanceof Error ? err.message : "실행 상세를 불러오지 못했습니다."
        );
      }
    },
    [syncControlsFromRun]
  );

  useEffect(() => {
    let active = true;
    setLoadingInit(true);
    Promise.all([fetchOpsPolicy(), fetchTrendSources(), fetchOpsRuns(30)])
      .then(([pol, src, runList]) => {
        if (!active) return;
        policyRef.current = pol;
        setPolicy(pol);
        setSources(src);
        setRuns(runList.runs);
        setPerUserCap(String(pol.per_user_value_cap));
        setTotalCap(String(pol.event_total_value_cap));
        if (runList.runs.length > 0) {
          loadRunDetail(runList.runs[0].run_id, pol);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof Error
            ? err.message
            : "정책 또는 실행 이력을 불러오지 못했습니다."
        );
      })
      .finally(() => {
        if (active) setLoadingInit(false);
      });
    return () => {
      active = false;
    };
  }, [loadRunDetail]);

  const refreshRunsList = async () => {
    try {
      const list = await fetchOpsRuns(30);
      setRuns(list.runs);
    } catch {
      // ignore background refresh error
    }
  };

  const submitNewRun = async (opts?: { demo?: boolean }) => {
    setSubmitting(true);
    setError(null);
    setNotice(null);

    let reqEventKind = eventKind;
    let reqSegment = segment;
    let reqStartDay = startDay;
    let reqDuration = durationDays;
    let reqPerUserCap = perUserCap ? Number(perUserCap) : null;
    let reqTotalCap = totalCap ? Number(totalCap) : null;
    let reqSourceKey = sourceKey;
    let reqGoal = goalMemo;

    if (opts?.demo) {
      // Pre-filled demo request designed to showcase budget cap block -> rewrite -> slider adjust -> approve -> apply
      reqEventKind = "login_bonus";
      reqSegment = "level_30_plus";
      reqStartDay = 20;
      reqDuration = 7;
      reqPerUserCap = 600;
      reqTotalCap = 3000000;
      reqSourceKey = "synthetic:eval_activity_drop";
      reqGoal =
        "[시연 요청] 고레벨 접속 회복을 위해 보석 최대치와 행동력·SSR 확정권을 함께 지급하는 대형 보상 이벤트를 기획해 주세요(예산 초과 시 정책 한도 내로 재작성).";
      setEventKind(reqEventKind);
      setSegment(reqSegment);
      setStartDay(reqStartDay);
      setDurationDays(reqDuration);
      setPerUserCap(String(reqPerUserCap));
      setTotalCap(String(reqTotalCap));
      setSourceKey(reqSourceKey);
      setGoalMemo(reqGoal);
    }

    const { source_type, source_id } = parseSourceKey(reqSourceKey);
    try {
      const created = await createOpsRun({
        kind: "event_plan",
        event_kind: reqEventKind,
        goal_memo: reqGoal,
        segment: reqSegment,
        start_day: reqStartDay,
        duration_days: reqDuration,
        per_user_budget_cap:
          reqPerUserCap && reqPerUserCap > 0 ? reqPerUserCap : null,
        event_total_budget_cap:
          reqTotalCap && reqTotalCap > 0 ? reqTotalCap : null,
        source_type,
        source_id,
        window_days: 14,
        demo_mode: Boolean(opts?.demo),
      });
      setActiveRun(created);
      syncControlsFromRun(created, policy);
      setNotice(
        `실행 ${created.run_id} 생성 완료 — 현재 상태: ${STATUS_META[created.status].label}`
      );
      await refreshRunsList();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "운영 요청 실행을 시작하지 못했습니다."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const runSimulation = useCallback(
    async (
      runId: string,
      nextRewardsMap: Record<string, number>,
      nextTargetUsers: number
    ) => {
      const reqId = ++simReqIdRef.current;
      const rewards: RewardGrantItem[] = Object.entries(nextRewardsMap)
        .filter(([, qty]) => qty > 0)
        .map(([item_id, qty_per_user]) => ({ item_id, qty_per_user }));
      setSimLoading(true);
      try {
        const res = await simulateOpsRunRewards(runId, {
          rewards,
          estimated_target_users: nextTargetUsers,
        });
        if (reqId !== simReqIdRef.current) return;
        setSimResult(res);
      } catch (err) {
        if (reqId !== simReqIdRef.current) return;
        setError(
          err instanceof Error ? err.message : "보상 시뮬레이션에 실패했습니다."
        );
      } finally {
        if (reqId === simReqIdRef.current) setSimLoading(false);
      }
    },
    []
  );

  const handleRewardSliderChange = (itemId: string, qty: number) => {
    const next = { ...simRewards, [itemId]: qty };
    setSimRewards(next);
    if (activeRun) {
      runSimulation(activeRun.run_id, next, simTargetUsers);
    }
  };

  const handleTargetUsersSliderChange = (users: number) => {
    setSimTargetUsers(users);
    if (activeRun) {
      runSimulation(activeRun.run_id, simRewards, users);
    }
  };

  const handleSaveHumanDraft = async () => {
    if (!activeRun) return;
    setBusyAction("save_draft");
    setError(null);
    setNotice(null);
    const latestDraft =
      activeRun.drafts.length > 0
        ? activeRun.drafts[activeRun.drafts.length - 1]
        : null;
    const rewards: RewardGrantItem[] = Object.entries(simRewards)
      .filter(([, qty]) => qty > 0)
      .map(([item_id, qty_per_user]) => ({ item_id, qty_per_user }));

    const content: OpsDraftContent = {
      plan: {
        background:
          editBg.trim() ||
          "{period} 기간 {segment_label} 대상 운영 이벤트 초안입니다.",
        target_metric_id: latestDraft?.content.plan.target_metric_id || "dau",
        target_description:
          latestDraft?.content.plan.target_description ||
          "{segment_label} 모험가를 대상으로 합니다.",
        participation_condition:
          editCond.trim() ||
          "이벤트 기간 중 접속하여 지정 조건을 달성하면 보상을 지급합니다.",
        risks: latestDraft?.content.plan.risks || [
          "보상 수량 및 일정은 운영자 최종 확정이 필요합니다.",
        ],
        success_check_plan:
          editCheck.trim() ||
          "{dau_latest} 및 {dau_avg_7d} 추이를 비교하되 전후 변화를 인과로 단정하지 않습니다.",
        prelaunch_checklist: latestDraft?.content.plan.prelaunch_checklist || [
          "지급 한도 및 일정 중복 최종 확인",
        ],
      },
      config: {
        event_kind:
          latestDraft?.content.config.event_kind ||
          activeRun.request.event_kind,
        segment:
          latestDraft?.content.config.segment || activeRun.request.segment,
        start_day:
          latestDraft?.content.config.start_day ?? activeRun.request.start_day,
        end_day:
          latestDraft?.content.config.end_day ??
          activeRun.request.start_day + activeRun.request.duration_days - 1,
        rewards,
        reward_multiplier:
          latestDraft?.content.config.reward_multiplier ?? 1.0,
      },
    };

    try {
      const updated = await saveOpsRunDraft(activeRun.run_id, {
        actor_label: actorLabel.trim() || "liveops-lead",
        note: editNote.trim() || "운영자 수동 수정 저장",
        content,
      });
      setActiveRun(updated);
      syncControlsFromRun(updated, policy);
      setNotice(
        `수정본 v${updated.drafts.length} 저장 및 코드 재검증 완료 (상태: ${STATUS_META[updated.status].label})`
      );
      await refreshRunsList();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "수정 저장에 실패했습니다."
      );
    } finally {
      setBusyAction(null);
    }
  };

  const handleDecision = async (
    action: "approve" | "reject" | "request_changes"
  ) => {
    if (!activeRun) return;
    setBusyAction(action);
    setError(null);
    setNotice(null);
    try {
      const updated = await submitOpsRunDecision(activeRun.run_id, {
        action,
        actor_label: actorLabel.trim() || "liveops-lead",
        note: decisionNote.trim(),
      });
      setActiveRun(updated);
      setDecisionNote("");
      setNotice(`결정 반영 완료 — 상태: ${STATUS_META[updated.status].label}`);
      await refreshRunsList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "결정 처리에 실패했습니다.");
    } finally {
      setBusyAction(null);
    }
  };

  const handleApply = async () => {
    if (!activeRun) return;
    setBusyAction("apply");
    setError(null);
    setNotice(null);
    try {
      const updated = await applyOpsRun(activeRun.run_id, {
        actor_label: actorLabel.trim() || "liveops-lead",
        note: decisionNote.trim() || "모의 운영 API 반영 실행",
      });
      setActiveRun(updated);
      setNotice(
        updated.status === "applied"
          ? `모의 운영 API 반영 완료 (멱등 키: ${updated.apply_result?.idempotency_key}, 시도 ${updated.apply_result?.attempts}회)`
          : `모의 반영 실패 (${updated.apply_result?.error_message || "재시도 한도 초과"})`
      );
      await refreshRunsList();
    } catch (err) {
      setError(err instanceof Error ? err.message : "모의 반영에 실패했습니다.");
    } finally {
      setBusyAction(null);
    }
  };

  const isApprovedOrAfter =
    activeRun !== null &&
    ["approved", "applying", "applied", "apply_failed"].includes(
      activeRun.status
    );
  const canEditDraft =
    activeRun !== null &&
    ["needs_human_edit", "awaiting_approval"].includes(activeRun.status);
  const canDecide = activeRun?.status === "awaiting_approval";
  const canApply =
    activeRun !== null &&
    ["approved", "apply_failed"].includes(activeRun.status);

  const displayRewardTable =
    simResult?.reward_table ?? activeRun?.reward_table ?? null;
  const displayViolations = simResult
    ? simResult.violations
    : activeRun?.latest_violations ?? [];

  return (
    <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 pb-16 sm:px-6">
      {/* Header + Demo CTA */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <ClipboardCheck className="h-5 w-5 text-indigo-600" />
              <h1 className="text-base font-bold text-slate-900">
                운영 요청 기획 · 정책 검증 · 승인 흐름 (LangGraph)
              </h1>
              <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                1단계 · 승인 전 반영 불가
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-600">
              근거 수집(코드) → 초안(AI) → 정책 검증·재작성(코드+AI) → 보상 계산(코드) → 문서 2종 → 승인 대기(interrupt) → 모의 반영(멱등 키).
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              disabled={submitting || loadingInit}
              onClick={() => submitNewRun({ demo: true })}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3.5 py-2 text-xs font-bold text-white shadow-xs hover:bg-amber-600 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              <Play className="h-3.5 w-3.5" />
              시연 시작 (한도 초과 → 차단·재작성)
            </button>
          </div>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-xs text-rose-900"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{error}</span>
        </div>
      )}

      {notice && (
        <div className="flex items-start gap-2 rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-xs text-emerald-900">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
          <span>{notice}</span>
        </div>
      )}

      {/* Request Input Form */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-bold text-slate-900">1. 새 운영 요청 입력</h2>
          {policy && (
            <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
              정책 출처: {policy.source} · 1인 상한 {policy.per_user_value_cap.toLocaleString()} {policy.currency_unit} · 총액 상한 {policy.event_total_value_cap.toLocaleString()}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3 lg:grid-cols-6">
          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              이벤트 목적 (유형)
            </label>
            <select
              aria-label="이벤트 유형"
              value={eventKind}
              onChange={(e) => setEventKind(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800"
            >
              {(policy?.event_kinds ?? ["login_bonus"]).map((k) => (
                <option key={k} value={k}>
                  {EVENT_KIND_KO[k] ?? k}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              대상 구간
            </label>
            <select
              aria-label="대상 구간"
              value={segment}
              onChange={(e) => setSegment(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800"
            >
              {(policy?.segments ?? ["all"]).map((s) => (
                <option key={s} value={s}>
                  {policy?.segment_rules[s]?.label ?? s} ({s})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              시작일 (Day) / 기간(일)
            </label>
            <div className="flex gap-1.5">
              <input
                aria-label="시작일"
                type="number"
                min={0}
                value={startDay}
                onChange={(e) => setStartDay(Number(e.target.value))}
                className="w-1/2 rounded-lg border border-slate-300 px-2 py-2 text-xs"
              />
              <input
                aria-label="기간 일수"
                type="number"
                min={1}
                max={60}
                value={durationDays}
                onChange={(e) => setDurationDays(Number(e.target.value))}
                className="w-1/2 rounded-lg border border-slate-300 px-2 py-2 text-xs"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              1인 예산 상한 ({policy?.currency_unit ?? "gem_equivalent"})
            </label>
            <input
              aria-label="1인 예산 상한"
              type="number"
              min={1}
              value={perUserCap}
              onChange={(e) => setPerUserCap(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
            />
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              이벤트 총액 상한
            </label>
            <input
              aria-label="총액 상한"
              type="number"
              min={1}
              value={totalCap}
              onChange={(e) => setTotalCap(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
            />
          </div>

          <div>
            <label className="mb-1 block text-[11px] font-semibold text-slate-600">
              참고 게임 데이터
            </label>
            <select
              aria-label="참고 데이터 선택"
              value={sourceKey}
              onChange={(e) => setSourceKey(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-xs text-slate-800"
            >
              <optgroup label="합성 평가 사례">
                {(sources?.synthetic_presets ?? []).map((p) => (
                  <option key={p.source_id} value={`synthetic:${p.source_id}`}>
                    {p.name}
                  </option>
                ))}
              </optgroup>
              {sources && sources.datalab_worlds.length > 0 && (
                <optgroup label="game-data-lab World">
                  {sources.datalab_worlds.map((w) => (
                    <option key={w.source_id} value={`datalab:${w.source_id}`}>
                      {w.name}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>
        </div>

        <div className="mt-3 flex flex-col gap-2 sm:flex-row">
          <input
            aria-label="목적 메모"
            type="text"
            value={goalMemo}
            onChange={(e) => setGoalMemo(e.target.value)}
            placeholder="운영 목적 메모 (비신뢰 데이터로 처리됨)"
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-800"
          />
          <button
            type="button"
            disabled={submitting || loadingInit}
            onClick={() => submitNewRun({ demo: false })}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
          >
            {submitting ? (
              <>
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                흐름 실행 중...
              </>
            ) : (
              <>
                <Sparkles className="h-3.5 w-3.5" />
                운영 요청 시작
              </>
            )}
          </button>
        </div>
      </section>

      {/* Main Workspace: Left Steps & History / Right Preview */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* LEFT COLUMN (4 cols): Run Selector + LangGraph Step Trace + Cost Summary */}
        <div className="space-y-4 lg:col-span-4">
          {/* Run History */}
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="mb-2 flex items-center justify-between">
              <h2 className="text-xs font-bold text-slate-900">
                실행 목록 ({runs.length}건)
              </h2>
              <button
                type="button"
                onClick={refreshRunsList}
                className="text-[11px] font-medium text-indigo-600 hover:underline"
              >
                새로고침
              </button>
            </div>
            {runs.length === 0 ? (
              <p className="rounded-lg bg-slate-50 p-3 text-xs text-slate-500">
                아직 실행 기록이 없습니다. 상단에서 &ldquo;시연 시작&rdquo; 또는 &ldquo;운영 요청 시작&rdquo;을 눌러 보세요.
              </p>
            ) : (
              <div className="max-h-52 space-y-1.5 overflow-y-auto pr-1">
                {runs.map((r) => {
                  const selected = activeRun?.run_id === r.run_id;
                  const meta = STATUS_META[r.status];
                  return (
                    <button
                      key={r.run_id}
                      type="button"
                      onClick={() => loadRunDetail(r.run_id)}
                      className={`w-full rounded-lg border p-2.5 text-left text-xs transition ${
                        selected
                          ? "border-indigo-400 bg-indigo-50/70"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-[11px] font-bold text-slate-900">
                          {r.run_id}
                        </span>
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${meta.badgeClass}`}
                        >
                          {meta.label}
                        </span>
                      </div>
                      <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                        <span>
                          {r.event_kind} · {r.segment}
                        </span>
                        <span className="font-mono">
                          재작성 {r.rewrite_count}회 · {r.total_ai_krw.toFixed(2)}원
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </section>

          {/* Step-by-step Execution Trace */}
          {activeRun && (
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-xs font-bold text-slate-900">
                  2. 단계 진행 · 비용 추적
                </h2>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${STATUS_META[activeRun.status].badgeClass}`}
                >
                  {STATUS_META[activeRun.status].label}
                </span>
              </div>

              {/* Totals strip */}
              <div className="mb-3 grid grid-cols-3 gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-center">
                <div>
                  <div className="text-[10px] text-slate-500">총 소요 시간</div>
                  <div className="font-mono text-xs font-bold text-slate-900">
                    {activeRun.total_duration_ms}ms
                  </div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">토큰 (입력/출력)</div>
                  <div className="font-mono text-xs font-bold text-slate-900">
                    {activeRun.total_input_tokens.toLocaleString()}/
                    {activeRun.total_output_tokens.toLocaleString()}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] text-slate-500">추정 AI 비용</div>
                  <div className="font-mono text-xs font-bold text-indigo-700">
                    {activeRun.total_ai_krw.toFixed(2)}원
                  </div>
                </div>
              </div>

              <div className="space-y-2">
                {activeRun.steps.map((s) => {
                  const sm = STEP_META[s.step] ?? { label: s.step, isAi: false };
                  const ok = s.status === "succeeded";
                  const isFallback = s.status === "fallback";
                  return (
                    <div
                      key={s.id}
                      className={`rounded-lg border p-2.5 text-xs ${
                        ok
                          ? "border-slate-200 bg-white"
                          : isFallback
                            ? "border-amber-200 bg-amber-50/50"
                            : "border-rose-200 bg-rose-50/50"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5 font-semibold text-slate-900">
                          {ok ? (
                            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" />
                          ) : isFallback ? (
                            <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                          ) : (
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
                          )}
                          <span>{sm.label}</span>
                        </div>
                        <div className="flex items-center gap-1">
                          {isFallback && (
                            <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900">
                              코드 양식으로 대체
                            </span>
                          )}
                          <span
                            className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                              sm.isAi
                                ? "bg-indigo-100 text-indigo-800"
                                : "bg-slate-100 text-slate-700"
                            }`}
                          >
                            {sm.isAi ? "AI 호출" : "코드 계산"}
                          </span>
                        </div>
                      </div>
                      <div className="mt-1 flex flex-wrap items-center justify-between gap-1 text-[11px] text-slate-500">
                        <span className="inline-flex items-center gap-1 font-mono">
                          <Clock className="h-3 w-3" />
                          {s.duration_ms}ms
                        </span>
                        {s.estimated_krw !== null && (
                          <span className="inline-flex items-center gap-1 font-mono text-indigo-700">
                            <Coins className="h-3 w-3" />
                            {s.estimated_krw.toFixed(2)}원 (
                            {s.input_tokens ?? 0}/{s.output_tokens ?? 0})
                          </span>
                        )}
                        {s.error_code && (
                          <span
                            className={`font-mono text-[10px] font-semibold ${
                              isFallback ? "text-amber-800" : "text-rose-700"
                            }`}
                          >
                            {s.error_code}
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Monthly shared budget bar */}
              <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                월 공유 AI 예산:{" "}
                <strong className="font-mono text-slate-900">
                  {activeRun.ai_status.budget.month_spent_krw.toLocaleString()}원
                </strong>{" "}
                / {activeRun.ai_status.budget.monthly_cap_krw.toLocaleString()}원
                {!activeRun.ai_status.ready && activeRun.ai_status.reason && (
                  <div className="mt-1 text-amber-800">
                    {activeRun.ai_status.reason}
                  </div>
                )}
              </div>
            </section>
          )}
        </div>

        {/* RIGHT COLUMN (8 cols): Validation & Rewrite Diff, Reward Simulator, Docs, Approval, Apply & Audit */}
        <div className="space-y-5 lg:col-span-8">
          {!activeRun ? (
            <section className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-xs text-slate-500">
              왼쪽에서 실행을 선택하거나 상단에서 새 운영 요청을 시작하세요.
            </section>
          ) : (
            <>
              {/* Policy Validation & Rewrite Comparison */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    {displayViolations.length === 0 ? (
                      <ShieldCheck className="h-4 w-4 text-emerald-600" />
                    ) : (
                      <ShieldAlert className="h-4 w-4 text-rose-600" />
                    )}
                    <h2 className="text-sm font-bold text-slate-900">
                      3. 정책 검증 결과 및 재작성 비교
                    </h2>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                      출처: 코드 검증 · 합성 정책
                    </span>
                  </div>
                  <span className="font-mono text-[11px] text-slate-500">
                    초안 버전 {activeRun.drafts.length}건 · AI 재작성{" "}
                    {activeRun.rewrite_count}회
                  </span>
                </div>

                {displayViolations.length === 0 ? (
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
                    현재 설정이 모든 합성 운영 정책(지급 한도, 아이템 ID, 레벨 제한, 기간, 일정 중복, 자유 문장 숫자 규칙)을 통과했습니다.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {displayViolations.map((v, idx) => (
                      <div
                        key={`${v.code}-${idx}`}
                        className="rounded-lg border border-rose-300 bg-rose-50 p-3 text-xs text-rose-900"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-mono text-[11px] font-bold text-rose-800">
                            [{v.code}] {v.field}
                          </span>
                          <span className="font-mono text-[11px] text-rose-700">
                            기준: {String(v.limit ?? "-")} / 실제:{" "}
                            {String(v.actual ?? "-")}
                          </span>
                        </div>
                        <p className="mt-1">{v.message}</p>
                      </div>
                    ))}
                  </div>
                )}

                {/* Before / After Draft Comparison when >= 2 drafts */}
                {activeRun.drafts.length >= 2 && (
                  <div className="mt-4">
                    <h3 className="mb-2 text-xs font-bold text-slate-800">
                      초안 비교 (차단된 초안 v1 vs 최신본 v
                      {activeRun.drafts[activeRun.drafts.length - 1].version})
                    </h3>
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                      {[
                        activeRun.drafts[0],
                        activeRun.drafts[activeRun.drafts.length - 1],
                      ].map((d) => (
                        <div
                          key={d.version}
                          className={`rounded-lg border p-3 text-xs ${
                            d.violations.length > 0
                              ? "border-rose-200 bg-rose-50/40"
                              : "border-emerald-200 bg-emerald-50/40"
                          }`}
                        >
                          <div className="mb-2 flex items-center justify-between">
                            <span className="font-bold text-slate-900">
                              v{d.version} ·{" "}
                              {d.author === "ai" ? "AI 작성" : "사람 수정"}
                            </span>
                            <span
                              className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                d.violations.length > 0
                                  ? "bg-rose-100 text-rose-800"
                                  : "bg-emerald-100 text-emerald-800"
                              }`}
                            >
                              {d.violations.length > 0
                                ? `위반 ${d.violations.length}건 차단`
                                : "정책 통과"}
                            </span>
                          </div>
                          <div className="space-y-1 text-[11px] text-slate-700">
                            <div>
                              대상:{" "}
                              <span className="font-mono">
                                {d.content.config.segment}
                              </span>{" "}
                              / 기간: Day {d.content.config.start_day}~
                              {d.content.config.end_day}
                            </div>
                            <div>
                              보상:{" "}
                              {d.content.config.rewards
                                .map((r) => `${r.item_id}×${r.qty_per_user}`)
                                .join(", ") || "없음"}
                            </div>
                            {d.violations.length > 0 && (
                              <div className="text-rose-700">
                                차단 사유:{" "}
                                {d.violations.map((v) => v.code).join(", ")}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </section>

              {/* Interactive Reward Simulator + Human Edit Save */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Sliders className="h-4 w-4 text-blue-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      4. 보상 시뮬레이션 및 수동 수정
                    </h2>
                    <span className="rounded bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-blue-700">
                      출처: 코드 계산 · 확정 필요
                    </span>
                  </div>
                  {simLoading && (
                    <span className="text-[11px] text-slate-500">계산 중...</span>
                  )}
                </div>

                {/* Sliders */}
                {policy && (
                  <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
                    <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                      {policy.items.map((item) => {
                        const qty = simRewards[item.item_id] ?? 0;
                        const maxSlider = Math.max(
                          item.max_per_user_per_event + 5,
                          Math.round(item.max_per_user_per_event * 1.5)
                        );
                        return (
                          <div key={item.item_id} className="text-xs">
                            <div className="flex items-center justify-between">
                              <span className="font-semibold text-slate-800">
                                {item.name}{" "}
                                <span className="font-mono text-[10px] text-slate-500">
                                  ({item.item_id} · 개당 {item.value})
                                </span>
                              </span>
                              <span className="font-mono font-bold text-slate-900">
                                {qty}개{" "}
                                <span className="text-[10px] font-normal text-slate-500">
                                  (상한 {item.max_per_user_per_event})
                                </span>
                              </span>
                            </div>
                            <input
                              aria-label={`${item.name} 수량 슬라이더`}
                              type="range"
                              min={0}
                              max={maxSlider}
                              value={qty}
                              onChange={(e) =>
                                handleRewardSliderChange(
                                  item.item_id,
                                  Number(e.target.value)
                                )
                              }
                              className="mt-1 w-full accent-indigo-600"
                            />
                          </div>
                        );
                      })}
                    </div>

                    <div className="border-t border-slate-200 pt-3 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-800">
                          예상 대상자 수 시뮬레이션 (합성 정책 비율 기준)
                        </span>
                        <span className="font-mono font-bold text-slate-900">
                          {simTargetUsers.toLocaleString()}명
                        </span>
                      </div>
                      <input
                        aria-label="예상 대상자 수 슬라이더"
                        type="range"
                        min={10}
                        max={20000}
                        step={10}
                        value={simTargetUsers}
                        onChange={(e) =>
                          handleTargetUsersSliderChange(Number(e.target.value))
                        }
                        className="mt-1 w-full accent-blue-600"
                      />
                    </div>
                  </div>
                )}

                {/* Code-computed reward table */}
                {displayRewardTable && (
                  <div className="mt-3 overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 bg-slate-50 text-[11px] text-slate-600">
                          <th className="px-3 py-2">아이템</th>
                          <th className="px-3 py-2 text-right">1인 수량</th>
                          <th className="px-3 py-2 text-right">개당 가치</th>
                          <th className="px-3 py-2 text-right">1인 합계</th>
                          <th className="px-3 py-2 text-right">예상 대상자</th>
                          <th className="px-3 py-2 text-right">총 가치</th>
                          <th className="px-3 py-2">출처 / 상태</th>
                        </tr>
                      </thead>
                      <tbody>
                        {displayRewardTable.rows.map((r) => (
                          <tr
                            key={r.item_id}
                            className="border-b border-slate-100"
                          >
                            <td className="px-3 py-2 font-medium text-slate-900">
                              {r.item_name}{" "}
                              <span className="font-mono text-[10px] text-slate-400">
                                {r.item_id}
                              </span>
                            </td>
                            <td className="px-3 py-2 text-right font-mono">
                              {r.qty_per_user.toLocaleString()}
                            </td>
                            <td className="px-3 py-2 text-right font-mono">
                              {r.unit_value}
                            </td>
                            <td className="px-3 py-2 text-right font-mono font-semibold">
                              {r.per_user_value.toLocaleString()}
                            </td>
                            <td className="px-3 py-2 text-right font-mono">
                              {r.estimated_target_users.toLocaleString()}명
                            </td>
                            <td className="px-3 py-2 text-right font-mono font-semibold">
                              {r.total_value.toLocaleString()}
                            </td>
                            <td className="px-3 py-2 text-[10px] text-slate-500">
                              {r.source} ·{" "}
                              <span className="font-semibold text-amber-700">
                                확정 필요
                              </span>
                            </td>
                          </tr>
                        ))}
                        <tr className="bg-slate-50 font-bold text-slate-900">
                          <td className="px-3 py-2">합계</td>
                          <td className="px-3 py-2" />
                          <td className="px-3 py-2" />
                          <td className="px-3 py-2 text-right font-mono">
                            {displayRewardTable.per_user_total_value.toLocaleString()}{" "}
                            {displayRewardTable.currency_unit}
                          </td>
                          <td className="px-3 py-2 text-right font-mono">
                            {displayRewardTable.estimated_target_users.toLocaleString()}
                            명
                          </td>
                          <td className="px-3 py-2 text-right font-mono">
                            {displayRewardTable.event_total_value.toLocaleString()}{" "}
                            {displayRewardTable.currency_unit}
                          </td>
                          <td className="px-3 py-2 text-[10px] text-amber-800">
                            {simResult ? "시뮬레이션(미저장)" : "저장본 · 확정 필요"}
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Human edit fields + Save button */}
                {canEditDraft && (
                  <div className="mt-4 space-y-2 rounded-lg border border-amber-200 bg-amber-50/40 p-3.5 text-xs">
                    <div className="flex items-center gap-1.5 font-bold text-amber-900">
                      <Edit3 className="h-3.5 w-3.5" />
                      사람 수정 저장 (자유 문장에 숫자 직접 입력 금지 · 자리표시자 사용)
                    </div>
                    <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
                      <div>
                        <label className="mb-0.5 block text-[10px] font-semibold text-slate-600">
                          기획 배경 문장
                        </label>
                        <input
                          type="text"
                          value={editBg}
                          onChange={(e) => setEditBg(e.target.value)}
                          className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                        />
                      </div>
                      <div>
                        <label className="mb-0.5 block text-[10px] font-semibold text-slate-600">
                          참여 조건 문장
                        </label>
                        <input
                          type="text"
                          value={editCond}
                          onChange={(e) => setEditCond(e.target.value)}
                          className="w-full rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                        />
                      </div>
                    </div>
                    <div className="flex flex-col gap-2 sm:flex-row">
                      <input
                        type="text"
                        value={editNote}
                        onChange={(e) => setEditNote(e.target.value)}
                        placeholder="수정 메모"
                        className="flex-1 rounded border border-slate-300 bg-white px-2.5 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        disabled={busyAction !== null}
                        onClick={handleSaveHumanDraft}
                        className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:bg-slate-400"
                      >
                        <Edit3 className="h-3.5 w-3.5" />
                        {busyAction === "save_draft"
                          ? "저장·재검증 중..."
                          : "수정 저장 (코드 재검증)"}
                      </button>
                    </div>
                  </div>
                )}
              </section>

              {/* Documents Preview (Internal Plan & User Notice) */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-indigo-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      5. 문서 2종 미리보기 (내부 기획서 · 유저 공지)
                    </h2>
                    {activeRun.documents && (
                      <span className="inline-flex items-center gap-1 rounded bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
                        <Bot className="h-3 w-3" />
                        {activeRun.documents.author === "ai"
                          ? "AI 작성 + 코드 수치 치환"
                          : "코드 기본 양식 + 코드 수치 치환"}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-1 text-xs">
                    <button
                      type="button"
                      onClick={() => setDocTab("plan")}
                      className={`rounded-md px-3 py-1 font-semibold ${
                        docTab === "plan"
                          ? "bg-white text-slate-900 shadow-xs"
                          : "text-slate-600"
                      }`}
                    >
                      내부 기획서
                    </button>
                    <button
                      type="button"
                      onClick={() => setDocTab("notice")}
                      className={`rounded-md px-3 py-1 font-semibold ${
                        docTab === "notice"
                          ? "bg-white text-slate-900 shadow-xs"
                          : "text-slate-600"
                      }`}
                    >
                      유저 공지 (내부 지표 제외)
                    </button>
                  </div>
                </div>

                {!activeRun.documents ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                    정책 검증을 통과하면 내부 기획서와 유저 공지가 생성됩니다.
                  </div>
                ) : (
                  <pre className="max-h-80 overflow-auto whitespace-pre-wrap rounded-lg border border-slate-200 bg-slate-50 p-4 font-sans text-xs leading-relaxed text-slate-800">
                    {docTab === "plan"
                      ? activeRun.documents.internal_plan_md
                      : activeRun.documents.user_notice_md}
                  </pre>
                )}
              </section>

              {/* Approval, Apply, Export & Audit Log */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h2 className="mb-3 text-sm font-bold text-slate-900">
                  6. 사람 승인 · 모의 운영 API 반영 · 마크다운 내보내기
                </h2>

                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">
                      담당자 라벨
                    </label>
                    <div className="relative">
                      <User className="pointer-events-none absolute top-2.5 left-2.5 h-3.5 w-3.5 text-slate-400" />
                      <input
                        aria-label="담당자 라벨"
                        type="text"
                        value={actorLabel}
                        onChange={(e) => setActorLabel(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 py-2 pr-2.5 pl-8 text-xs"
                      />
                    </div>
                  </div>
                  <div className="md:col-span-2">
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">
                      승인 / 반려 / 반영 메모
                    </label>
                    <input
                      aria-label="승인 메모"
                      type="text"
                      value={decisionNote}
                      onChange={(e) => setDecisionNote(e.target.value)}
                      placeholder="검토 사유 또는 수정 요청 내용을 입력하세요"
                      className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                    />
                  </div>
                </div>

                {/* Decision buttons */}
                <div className="mt-3 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={!canDecide || busyAction !== null}
                    onClick={() => handleDecision("approve")}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                  >
                    <CheckCircle2 className="h-3.5 w-3.5" />
                    승인
                  </button>
                  <button
                    type="button"
                    disabled={!canDecide || busyAction !== null}
                    onClick={() => handleDecision("request_changes")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3.5 py-2 text-xs font-semibold text-amber-900 hover:bg-amber-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                    수정 요청
                  </button>
                  <button
                    type="button"
                    disabled={!canDecide || busyAction !== null}
                    onClick={() => handleDecision("reject")}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-800 hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <XCircle className="h-3.5 w-3.5" />
                    반려
                  </button>

                  <div className="mx-1 hidden h-5 w-px bg-slate-200 sm:block" />

                  <button
                    type="button"
                    disabled={!canApply || busyAction !== null}
                    onClick={handleApply}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                  >
                    {!isApprovedOrAfter ? (
                      <Lock className="h-3.5 w-3.5" />
                    ) : (
                      <Send className="h-3.5 w-3.5" />
                    )}
                    {busyAction === "apply"
                      ? "모의 반영 중..."
                      : "모의 운영 API 반영"}
                  </button>

                  {isApprovedOrAfter ? (
                    <>
                      <a
                        href={getOpsRunExportUrl(
                          activeRun.run_id,
                          "plan",
                          actorLabel
                        )}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <Download className="h-3.5 w-3.5" />
                        기획서 내보내기
                      </a>
                      <a
                        href={getOpsRunExportUrl(
                          activeRun.run_id,
                          "notice",
                          actorLabel
                        )}
                        className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                      >
                        <Download className="h-3.5 w-3.5" />
                        공지 내보내기
                      </a>
                    </>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-[11px] text-slate-500">
                      <Lock className="h-3 w-3" />
                      승인 전에는 반영·내보내기 불가 (서버 409 보호)
                    </span>
                  )}
                </div>

                {/* Apply Result */}
                {activeRun.apply_result && (
                  <div
                    className={`mt-4 rounded-lg border p-3 text-xs ${
                      activeRun.apply_result.status === "applied"
                        ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                        : "border-rose-200 bg-rose-50 text-rose-900"
                    }`}
                  >
                    <div className="font-bold">
                      모의 운영 반영 결과:{" "}
                      {activeRun.apply_result.status === "applied"
                        ? "반영 완료"
                        : "반영 실패"}
                    </div>
                    <div className="mt-1 flex flex-wrap gap-4 font-mono text-[11px]">
                      <span>
                        멱등 키: {activeRun.apply_result.idempotency_key}
                      </span>
                      <span>시도 횟수: {activeRun.apply_result.attempts}회</span>
                      {activeRun.apply_result.mock_event_id && (
                        <span>
                          모의 이벤트 ID: MOCK-
                          {activeRun.apply_result.mock_event_id}
                        </span>
                      )}
                      {activeRun.apply_result.applied_at_utc && (
                        <span>
                          시각: {activeRun.apply_result.applied_at_utc}
                        </span>
                      )}
                    </div>
                    {activeRun.apply_result.error_message && (
                      <div className="mt-1 text-rose-700">
                        오류: {activeRun.apply_result.error_message}
                      </div>
                    )}
                  </div>
                )}

                {/* Audit Log */}
                <div className="mt-4">
                  <h3 className="mb-2 text-xs font-bold text-slate-800">
                    감사 기록 ({activeRun.audit_log.length}건)
                  </h3>
                  {activeRun.audit_log.length === 0 ? (
                    <p className="text-xs text-slate-500">
                      아직 기록된 승인·수정·반영 이력이 없습니다.
                    </p>
                  ) : (
                    <div className="space-y-1.5">
                      {activeRun.audit_log.map((a) => (
                        <div
                          key={a.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
                        >
                          <div className="flex items-center gap-2">
                            <span className="rounded bg-slate-200 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-800">
                              {a.action}
                            </span>
                            <span className="font-semibold text-slate-800">
                              {a.actor_label}
                            </span>
                            {a.note && (
                              <span className="text-slate-600">{a.note}</span>
                            )}
                          </div>
                          <span className="font-mono text-[10px] text-slate-400">
                            {a.created_at_utc}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </section>
            </>
          )}
        </div>
      </div>
    </main>
  );
}
