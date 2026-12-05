"use client";

import {
  AlertCircle,
  AlertTriangle,
  Bot,
  Calendar,
  CheckCircle2,
  Coins,
  Lightbulb,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import {
  fetchProposalContext,
  fetchTrendSources,
  generateEventProposals,
  submitProposalDecision,
} from "@/lib/api";
import type {
  ProposalContextResponse,
  ProposalDecisionType,
  TrendSourcesResponse,
} from "@/types/gameops";

const DECISION_META: Record<
  ProposalDecisionType,
  { label: string; symbol: string; cls: string }
> = {
  adopted: {
    label: "채택",
    symbol: "✓",
    cls: "bg-emerald-100 text-emerald-800 border-emerald-200",
  },
  deferred: {
    label: "보류",
    symbol: "…",
    cls: "bg-amber-100 text-amber-900 border-amber-200",
  },
  rejected: {
    label: "기각",
    symbol: "✕",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
  },
};

function ProposalsInner() {
  const searchParams = useSearchParams();
  const initType =
    searchParams.get("source_type") === "datalab" ? "datalab" : "synthetic";
  const initId = searchParams.get("source_id") || "eval_activity_drop";
  const initDays = Number(searchParams.get("days") || "14") || 14;

  const [sources, setSources] = useState<TrendSourcesResponse | null>(null);
  const [selectedKey, setSelectedKey] = useState(`${initType}:${initId}`);
  const [days, setDays] = useState<number>(initDays);
  const [data, setData] = useState<ProposalContextResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);
  const requestIdRef = useRef(0);

  // Per-proposal decision form state
  const [reviewer, setReviewer] = useState("liveops-lead");
  const [notesByProp, setNotesByProp] = useState<Record<string, string>>({});
  const [savingPropId, setSavingPropId] = useState<string | null>(null);
  const [saveNotice, setSaveNotice] = useState<string | null>(null);

  const parseKey = (
    key: string
  ): { source_type: "synthetic" | "datalab"; source_id: string } => {
    const idx = key.indexOf(":");
    const st = key.slice(0, idx) === "datalab" ? "datalab" : "synthetic";
    return { source_type: st, source_id: key.slice(idx + 1) };
  };

  const loadContext = useCallback(async (key: string, winDays: number) => {
    const reqId = ++requestIdRef.current;
    const { source_type, source_id } = parseKey(key);
    setLoading(true);
    setError(null);
    setAiError(null);
    setSaveNotice(null);
    try {
      const res = await fetchProposalContext({
        source_type,
        source_id,
        days: winDays,
      });
      if (reqId !== requestIdRef.current) return;
      setData(res);
    } catch (err) {
      if (reqId !== requestIdRef.current) return;
      setData(null);
      setError(
        err instanceof Error
          ? err.message
          : "이벤트 제안 컨텍스트를 불러오지 못했습니다."
      );
    } finally {
      if (reqId === requestIdRef.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    let active = true;
    fetchTrendSources()
      .then((src) => {
        if (active) setSources(src);
      })
      .catch(() => {});
    loadContext(`${initType}:${initId}`, initDays);
    return () => {
      active = false;
    };
  }, [initType, initId, initDays, loadContext]);

  const handleGenerate = async () => {
    const { source_type, source_id } = parseKey(selectedKey);
    setGenerating(true);
    setAiError(null);
    try {
      const res = await generateEventProposals({
        source_type,
        source_id,
        days,
      });
      setData(res);
    } catch (err) {
      setAiError(
        err instanceof Error ? err.message : "이벤트 제안 생성에 실패했습니다."
      );
      loadContext(selectedKey, days).catch(() => {});
    } finally {
      setGenerating(false);
    }
  };

  const handleDecision = async (
    proposalId: string,
    proposalTitle: string,
    decision: ProposalDecisionType
  ) => {
    if (!data) return;
    setSavingPropId(proposalId);
    setSaveNotice(null);
    setError(null);
    try {
      const rec = await submitProposalDecision({
        snapshot_id: data.snapshot.snapshot_id,
        proposal_id: proposalId,
        proposal_title: proposalTitle,
        decision,
        reviewer_label: reviewer.trim() || "liveops-lead",
        note: (notesByProp[proposalId] || "").trim(),
      });
      setData((prev) =>
        prev ? { ...prev, decisions: [rec, ...prev.decisions] } : prev
      );
      setNotesByProp((prev) => ({ ...prev, [proposalId]: "" }));
      setSaveNotice(
        `[${proposalId}] ${DECISION_META[decision].label} 결정이 이력에 기록되었습니다.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "결정 저장에 실패했습니다.");
    } finally {
      setSavingPropId(null);
    }
  };

  const snapshot = data?.snapshot;
  const aiStatus = data?.ai_status;
  const content = data?.content;
  const metadata = data?.metadata;

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      {/* Header & Selector */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4 w-4 text-indigo-600" />
              <h1 className="text-base font-bold text-slate-900">
                라이브옵스 이벤트 제안
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-600">
              동향 결과와 과거 라이브옵스 이벤트 기록을 바탕으로 최대 3건의 이벤트 초안을 제안받고 운영자가 채택·보류·기각을 기록합니다.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="제안 기준 대상 선택"
              value={selectedKey}
              onChange={(e) => {
                setSelectedKey(e.target.value);
                loadContext(e.target.value, days);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <optgroup label="합성 평가 사례">
                {(sources?.synthetic_presets ?? []).map((p) => (
                  <option key={p.source_id} value={`synthetic:${p.source_id}`}>
                    {p.name}
                  </option>
                ))}
              </optgroup>
              {sources && sources.datalab_worlds.length > 0 && (
                <optgroup label="game-data-lab 연결 World">
                  {sources.datalab_worlds.map((w) => (
                    <option key={w.source_id} value={`datalab:${w.source_id}`}>
                      {w.name} ({w.available_days}일)
                    </option>
                  ))}
                </optgroup>
              )}
            </select>

            <select
              aria-label="제안 기준 기간"
              value={days}
              onChange={(e) => {
                const nextDays = Number(e.target.value);
                setDays(nextDays);
                loadContext(selectedKey, nextDays);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <option value={7}>최근 7일</option>
              <option value={14}>최근 14일</option>
              <option value={30}>최근 30일</option>
            </select>
          </div>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          동향 결과와 과거 이벤트 기록을 불러오는 중입니다...
        </div>
      ) : (
        data &&
        snapshot && (
          <>
            {/* Insufficient Data Banner (when no past events or <3 days) */}
            {data.is_insufficient_for_proposals && (
              <section
                role="status"
                className="rounded-xl border border-amber-300 bg-amber-50 p-5 text-xs text-amber-950"
              >
                <div className="flex items-center gap-2 text-sm font-bold text-amber-900">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  자료 부족 · 이벤트 제안 불가
                </div>
                <p className="mt-1.5 leading-relaxed">
                  {data.insufficient_reason}
                </p>
                <p className="mt-1 text-[11px] text-amber-800">
                  과거 이벤트 기록이나 충분한 관측 일수가 없을 때는 근거 있는 제안처럼 꾸며내지 않고 제안 생성을 차단합니다.
                </p>
              </section>
            )}

            {/* Input Context: Past LiveOps Events & Priority Trends */}
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Calendar className="h-4 w-4 text-blue-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      과거 라이브옵스 이벤트 기록 ({snapshot.liveops_events.length}건)
                    </h2>
                  </div>
                </div>

                {snapshot.liveops_events.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-600">
                    자료 부족 — 과거 라이브옵스 이벤트 기록이 없습니다.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {snapshot.liveops_events.map((ev) => (
                      <div
                        key={ev.liveops_id}
                        className="rounded-lg border border-slate-200 bg-slate-50/50 p-3 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-slate-900">
                            {ev.title}
                          </span>
                          <span className="rounded bg-indigo-100 px-2 py-0.5 font-mono text-[10px] font-semibold text-indigo-800">
                            {ev.liveops_id}
                          </span>
                        </div>
                        <div className="mt-1 flex flex-wrap gap-3 text-[11px] text-slate-600">
                          <span>유형: {ev.event_kind}</span>
                          <span>
                            기간: Day {ev.start_day} ~ Day {ev.end_day}
                          </span>
                          <span>보상 배수: ×{ev.reward_multiplier}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h2 className="mb-3 text-sm font-bold text-slate-900">
                  현재 우선 확인 동향 요약
                </h2>
                {snapshot.priority_items.length === 0 ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
                    우선 확인 변동 항목이 없거나 자료가 부족합니다.
                  </div>
                ) : (
                  <div className="space-y-2">
                    {snapshot.priority_items.map((item) => (
                      <div
                        key={item.metric_id}
                        className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/50 p-3 text-xs"
                      >
                        <div>
                          <div className="font-bold text-slate-900">
                            {item.rank}. {item.label}{" "}
                            <span className="font-mono text-[10px] font-normal text-slate-400">
                              ({item.metric_id})
                            </span>
                          </div>
                          <div className="text-[11px] text-slate-600">
                            {item.reason}
                          </div>
                        </div>
                        <span className="font-mono font-bold text-slate-900">
                          {item.latest_value?.toLocaleString()} {item.unit}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>

            {/* Claude Event Proposal Panel */}
            <section className="rounded-xl border border-indigo-200 bg-white p-5 shadow-xs">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Bot className="h-4 w-4 text-indigo-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      Claude 이벤트 제안 (최대 3건 · 예상 효과 수치 생성 금지)
                    </h2>
                    {metadata?.cached && (
                      <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                        캐시 재사용 (추가 비용 0원)
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    인용된 지표 ID와 과거 이벤트 ID 존재 여부 및 예상 효과 수치 미포함을 코드로 검증한 뒤 표시합니다.
                  </p>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-2">
                  {aiStatus && (
                    <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700">
                      <Coins className="h-3.5 w-3.5 text-amber-600" />
                      <span>
                        월 누적{" "}
                        <strong className="font-mono">
                          {aiStatus.budget.month_spent_krw.toLocaleString()}원
                        </strong>{" "}
                        / {aiStatus.budget.monthly_cap_krw.toLocaleString()}원
                      </span>
                    </div>
                  )}

                  {!content && (
                    <button
                      type="button"
                      disabled={
                        generating ||
                        data.is_insufficient_for_proposals ||
                        !aiStatus?.ready
                      }
                      onClick={handleGenerate}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {generating ? (
                        <>
                          <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                          제안 생성 중...
                        </>
                      ) : (
                        <>
                          <Sparkles className="h-3.5 w-3.5" />
                          Claude 이벤트 제안 생성
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>

              {!content && !data.is_insufficient_for_proposals && aiStatus && !aiStatus.ready && (
                <div className="mt-3 flex items-start gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                  <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
                  <span>{aiStatus.reason}</span>
                </div>
              )}

              {aiError && (
                <div
                  role="alert"
                  className="mt-3 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800"
                >
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{aiError}</span>
                </div>
              )}

              {saveNotice && (
                <div className="mt-3 flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                  <CheckCircle2 className="h-4 w-4" />
                  <span>{saveNotice}</span>
                </div>
              )}

              {content && metadata && (
                <div className="mt-4 space-y-4 border-t border-slate-100 pt-4">
                  <div className="rounded-lg border border-indigo-100 bg-indigo-50/40 p-3.5 text-sm text-slate-800">
                    {content.summary}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
                    <span>검토자 이름:</span>
                    <input
                      type="text"
                      value={reviewer}
                      onChange={(e) => setReviewer(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs text-slate-800"
                    />
                  </div>

                  <div className="space-y-3">
                    {content.proposals.map((prop) => (
                      <article
                        key={prop.proposal_id}
                        className="rounded-xl border border-slate-200 bg-slate-50/50 p-4 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded bg-indigo-600 px-2 py-0.5 font-mono text-[10px] font-bold text-white">
                              {prop.proposal_id}
                            </span>
                            <span className="rounded bg-slate-200 px-2 py-0.5 text-[10px] font-semibold text-slate-700">
                              {prop.event_type}
                            </span>
                            <h3 className="text-sm font-bold text-slate-900">
                              {prop.title}
                            </h3>
                          </div>
                          <span className="text-[11px] font-medium text-emerald-700">
                            ✓ 인용·예측금지 검증 통과
                          </span>
                        </div>

                        <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-3">
                          <div className="rounded border border-slate-200 bg-white p-2.5">
                            <div className="text-[10px] text-slate-500">대상 구간</div>
                            <div className="mt-0.5 font-semibold text-slate-900">
                              {prop.target_segment}
                            </div>
                          </div>
                          <div className="rounded border border-slate-200 bg-white p-2.5">
                            <div className="text-[10px] text-slate-500">제안 기간</div>
                            <div className="mt-0.5 font-semibold text-slate-900">
                              {prop.duration_days}일
                            </div>
                          </div>
                          <div className="rounded border border-slate-200 bg-white p-2.5">
                            <div className="text-[10px] text-slate-500">목표 지표</div>
                            <div className="mt-0.5 font-mono font-semibold text-indigo-700">
                              {prop.target_metric_id}
                            </div>
                          </div>
                        </div>

                        <p className="mt-3 leading-relaxed text-slate-700">
                          {prop.rationale}
                        </p>

                        <div className="mt-2.5 flex flex-wrap gap-1.5">
                          <span className="text-[11px] text-slate-500">근거 지표:</span>
                          {prop.evidence_metric_ids.map((mid) => (
                            <span
                              key={mid}
                              className="rounded border border-blue-200 bg-blue-50 px-1.5 py-0.5 font-mono text-[10px] text-blue-800"
                            >
                              {mid}
                            </span>
                          ))}
                          <span className="ml-2 text-[11px] text-slate-500">
                            과거 이벤트:
                          </span>
                          {prop.evidence_event_ids.map((eid) => (
                            <span
                              key={eid}
                              className="rounded border border-indigo-200 bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] text-indigo-800"
                            >
                              {eid}
                            </span>
                          ))}
                        </div>

                        <div className="mt-3 grid grid-cols-1 gap-2 md:grid-cols-2">
                          <div className="rounded border border-amber-200 bg-amber-50/50 p-2.5">
                            <div className="mb-1 font-semibold text-amber-900">
                              예상 위험
                            </div>
                            <ul className="list-disc space-y-0.5 pl-4 text-amber-950">
                              {prop.risks.map((r) => (
                                <li key={r}>{r}</li>
                              ))}
                            </ul>
                          </div>
                          <div className="rounded border border-slate-200 bg-white p-2.5">
                            <div className="mb-1 font-semibold text-slate-900">
                              확인할 방법
                            </div>
                            <p className="text-slate-700">
                              {prop.verification_plan}
                            </p>
                          </div>
                        </div>

                        {/* Adopt / Defer / Reject Controls */}
                        <div className="mt-3 flex flex-col gap-2 border-t border-slate-200 pt-3 sm:flex-row sm:items-center">
                          <input
                            type="text"
                            value={notesByProp[prop.proposal_id] || ""}
                            onChange={(e) =>
                              setNotesByProp((prev) => ({
                                ...prev,
                                [prop.proposal_id]: e.target.value,
                              }))
                            }
                            placeholder="채택·보류·기각 사유 메모..."
                            className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-800"
                          />
                          <div className="flex shrink-0 gap-1.5">
                            {(["adopted", "deferred", "rejected"] as const).map(
                              (dec) => (
                                <button
                                  key={dec}
                                  type="button"
                                  disabled={savingPropId === prop.proposal_id}
                                  onClick={() =>
                                    handleDecision(prop.proposal_id, prop.title, dec)
                                  }
                                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition hover:opacity-90 disabled:opacity-40 ${DECISION_META[dec].cls}`}
                                >
                                  {DECISION_META[dec].symbol}{" "}
                                  {DECISION_META[dec].label}
                                </button>
                              )
                            )}
                          </div>
                        </div>
                      </article>
                    ))}
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                    <span>{content.limitations.join(" · ")}</span>
                    <span className="font-mono">
                      {metadata.model} · in {metadata.input_tokens}/out{" "}
                      {metadata.output_tokens} · 약 {metadata.estimated_krw}원
                    </span>
                  </div>
                </div>
              )}
            </section>

            {/* Saved Decision History */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-sm font-bold text-slate-900">
                운영자 채택 · 보류 · 기각 이력 ({data.decisions.length}건)
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                모든 결정은 검토 이력으로만 남으며 실제 게임 서버에 자동 반영되지 않습니다.
              </p>

              {data.decisions.length === 0 ? (
                <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-500">
                  아직 저장된 결정 이력이 없습니다.
                </div>
              ) : (
                <div className="mt-3 space-y-2">
                  {data.decisions.map((d) => {
                    const meta = DECISION_META[d.decision];
                    return (
                      <div
                        key={d.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50/50 px-3.5 py-2.5 text-xs"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${meta.cls}`}
                          >
                            {meta.symbol} {meta.label}
                          </span>
                          <span className="font-mono text-[11px] text-slate-500">
                            {d.proposal_id}
                          </span>
                          <span className="font-semibold text-slate-900">
                            {d.proposal_title}
                          </span>
                          <span className="text-slate-600">
                            ({d.reviewer_label})
                          </span>
                          {d.note && (
                            <span className="text-slate-700">— {d.note}</span>
                          )}
                        </div>
                        <span className="font-mono text-[10px] text-slate-400">
                          {d.created_at_utc}
                        </span>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
                <ShieldCheck className="h-4 w-4 text-slate-600" />
                이벤트 제안 원칙 및 한계
              </div>
              <p>
                예상 효과 수치는 생성하지 않으며, 과거 이벤트 전후의 지표 차이를 이벤트 효과로 단정하지 않습니다. 게임 라이브 설정 반영 기능은 포함하지 않습니다.
              </p>
            </footer>
          </>
        )
      )}
    </main>
  );
}

export default function EventProposalsPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto max-w-6xl px-4 py-12 text-center text-xs text-slate-500">
          이벤트 제안 화면을 준비 중입니다...
        </main>
      }
    >
      <ProposalsInner />
    </Suspense>
  );
}
