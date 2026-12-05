"use client";

import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  BookOpen,
  Bot,
  ChevronDown,
  ChevronUp,
  Coins,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  fetchTrendSnapshot,
  fetchTrendSources,
  generateTrendBriefing,
} from "@/lib/api";
import type {
  TrendSnapshotResponse,
  TrendSourcesResponse,
} from "@/types/gameops";

function fmtPct(v: number | null): string {
  if (v === null) return "-";
  return `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
}

export default function TrendsBriefingPage() {
  const [sources, setSources] = useState<TrendSourcesResponse | null>(null);
  const [selectedKey, setSelectedKey] = useState<string>(
    "synthetic:eval_activity_drop"
  );
  const [days, setDays] = useState<number>(14);
  const [data, setData] = useState<TrendSnapshotResponse | null>(null);
  const [showDefs, setShowDefs] = useState(false);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);
  const requestIdRef = useRef(0);

  const parseKey = (
    key: string
  ): { source_type: "synthetic" | "datalab"; source_id: string } => {
    const idx = key.indexOf(":");
    const st = key.slice(0, idx) === "datalab" ? "datalab" : "synthetic";
    return { source_type: st, source_id: key.slice(idx + 1) };
  };

  const loadSnapshot = useCallback(async (key: string, winDays: number) => {
    const reqId = ++requestIdRef.current;
    const { source_type, source_id } = parseKey(key);
    setLoading(true);
    setError(null);
    setAiError(null);
    try {
      const res = await fetchTrendSnapshot({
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
        err instanceof Error ? err.message : "동향 집계를 불러오지 못했습니다."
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
        if (!active) return;
        setSources(src);
      })
      .catch(() => {});
    loadSnapshot("synthetic:eval_activity_drop", 14);
    return () => {
      active = false;
    };
  }, [loadSnapshot]);

  const handleGenerateSummary = async () => {
    const { source_type, source_id } = parseKey(selectedKey);
    setGenerating(true);
    setAiError(null);
    try {
      const res = await generateTrendBriefing({
        source_type,
        source_id,
        days,
      });
      setData(res);
    } catch (err) {
      setAiError(
        err instanceof Error ? err.message : "AI 동향 요약 생성에 실패했습니다."
      );
      loadSnapshot(selectedKey, days).catch(() => {});
    } finally {
      setGenerating(false);
    }
  };

  const snapshot = data?.snapshot;
  const aiStatus = data?.ai_status;
  const briefing = data?.briefing;
  const metadata = data?.metadata;
  const parsed = parseKey(selectedKey);

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      {/* Header & Source Selector */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <TrendingUp className="h-4 w-4 text-blue-600" />
              <h1 className="text-base font-bold text-slate-900">
                일일 동향 브리핑
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-600">
              world 또는 합성 사례를 선택하면 코드가 최근 일자와 직전 7일 평균을 집계하고, 필요 시 버튼으로 Claude 요약을 생성합니다.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="동향 대상 선택"
              value={selectedKey}
              onChange={(e) => {
                setSelectedKey(e.target.value);
                loadSnapshot(e.target.value, days);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <optgroup label="합성 평가 사례 (데이터 서버 없이 동작)">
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
              aria-label="집계 기간 선택"
              value={days}
              onChange={(e) => {
                const nextDays = Number(e.target.value);
                setDays(nextDays);
                loadSnapshot(selectedKey, nextDays);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <option value={7}>최근 7일</option>
              <option value={14}>최근 14일</option>
              <option value={30}>최근 30일</option>
            </select>

            <Link
              href={`/proposals?source_type=${encodeURIComponent(
                parsed.source_type
              )}&source_id=${encodeURIComponent(parsed.source_id)}&days=${days}`}
              className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
            >
              이 동향으로 이벤트 제안
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
        </div>

        {sources && !sources.datalab_configured && (
          <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
            game-data-lab 서버 미연결 상태입니다. 5종의 합성 평가 사례로 전체 동향 집계·차트·검증 기능을 바로 확인할 수 있습니다.
          </div>
        )}
        {sources?.datalab_error && (
          <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] text-amber-900">
            game-data-lab 목록 조회 주의: {sources.datalab_error}
          </div>
        )}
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
          일일 동향 지표를 코드로 집계하는 중입니다...
        </div>
      ) : (
        snapshot && (
          <>
            {/* Data Warnings / Insufficient Data Banner */}
            {(snapshot.is_insufficient_data || snapshot.data_warnings.length > 0) && (
              <section className="rounded-xl border border-amber-200 bg-amber-50/80 p-4 text-xs text-amber-950">
                <div className="mb-1.5 flex items-center gap-1.5 font-bold">
                  <AlertTriangle className="h-4 w-4 text-amber-600" />
                  {snapshot.is_insufficient_data
                    ? "자료 부족 및 데이터 결함 안내"
                    : "데이터 누락·결함 확인 안내"}
                </div>
                <ul className="list-disc space-y-1 pl-5">
                  {snapshot.data_warnings.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </section>
            )}

            {/* 7 Metric Cards (including explicit "자료 없음") */}
            <section className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-bold text-slate-900">
                    핵심 지표 요약 ({snapshot.latest_utc_date || "일자 없음"} 기준 · 총 {snapshot.window_days}일)
                  </h2>
                  <p className="text-xs text-slate-500">
                    어제 대비 및 직전 7일 평균 대비 변화는 모두 코드로 계산되며, 제공 데이터로 정의할 수 없는 지표는 &quot;자료 없음&quot;으로 표시합니다.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setShowDefs((v) => !v)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <BookOpen className="h-3.5 w-3.5" />
                  분자·분모·기간 정의 {showDefs ? "접기" : "보기"}
                  {showDefs ? (
                    <ChevronUp className="h-3.5 w-3.5" />
                  ) : (
                    <ChevronDown className="h-3.5 w-3.5" />
                  )}
                </button>
              </div>

              {showDefs && (
                <div className="grid grid-cols-1 gap-2 rounded-xl border border-indigo-100 bg-indigo-50/50 p-4 text-xs text-slate-700 md:grid-cols-2">
                  {snapshot.metrics.map((m) => (
                    <div
                      key={m.metric_id}
                      className="rounded-lg border border-indigo-100 bg-white p-3"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900">
                          {m.label}
                        </span>
                        <span className="font-mono text-[10px] text-indigo-700">
                          {m.metric_id}
                        </span>
                      </div>
                      <div className="mt-1 space-y-0.5 text-[11px] text-slate-600">
                        <div>• 분자: {m.definition.numerator}</div>
                        <div>• 분모: {m.definition.denominator}</div>
                        <div>• 기간: {m.definition.period}</div>
                        <div className="text-slate-500">
                          ※ {m.definition.caveat}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {snapshot.metrics.map((m) => (
                  <div
                    key={m.metric_id}
                    className={`rounded-xl border p-4 shadow-xs ${
                      m.available
                        ? "border-slate-200 bg-white"
                        : "border-dashed border-slate-300 bg-slate-50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 text-xs">
                      <span className="font-semibold text-slate-700">
                        {m.label}
                      </span>
                      <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-500">
                        {m.unit}
                      </span>
                    </div>

                    {!m.available ? (
                      <div className="mt-2.5">
                        <div className="inline-flex rounded bg-slate-200 px-2 py-0.5 text-xs font-bold text-slate-700">
                          자료 없음
                        </div>
                        <p className="mt-1.5 text-[11px] text-slate-500">
                          {m.unavailable_reason}
                        </p>
                      </div>
                    ) : (
                      <>
                        <div className="mt-2 font-mono text-2xl font-bold text-slate-900">
                          {m.latest_value?.toLocaleString()}
                          {m.unit === "%" ? "%" : ""}
                        </div>
                        <div className="mt-2 space-y-0.5 border-t border-slate-100 pt-2 text-[11px]">
                          <div className="flex items-center justify-between">
                            <span className="text-slate-500">어제 대비</span>
                            <span className="font-mono font-semibold text-slate-800">
                              {fmtPct(m.vs_yesterday_pct)}
                            </span>
                          </div>
                          <div className="flex items-center justify-between">
                            <span className="text-slate-500">직전 7일 평균 대비</span>
                            <span className="font-mono font-semibold text-slate-800">
                              {fmtPct(m.vs_7d_avg_pct)}
                            </span>
                          </div>
                        </div>
                      </>
                    )}
                  </div>
                ))}
              </div>
            </section>

            {/* Priority Check Ranking (Deterministic) */}
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <h2 className="text-sm font-bold text-slate-900">
                먼저 확인할 항목 순위 (코드 계산)
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                어제 대비 및 직전 7일 평균 대비 변동폭이 큰 순서로 정렬했습니다.
              </p>

              {snapshot.priority_items.length === 0 ? (
                <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
                  {snapshot.is_insufficient_data
                    ? "집계 일수가 부족해 우선 순위를 산출하지 않았습니다."
                    : "유의미한 변동이 관측된 항목이 없습니다."}
                </div>
              ) : (
                <div className="mt-3 grid grid-cols-1 gap-2.5 md:grid-cols-2">
                  {snapshot.priority_items.map((item) => (
                    <div
                      key={item.metric_id}
                      className="flex items-start justify-between gap-3 rounded-lg border border-slate-200 bg-slate-50/60 p-3.5 text-xs"
                    >
                      <div className="flex items-start gap-2.5">
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-900 font-mono text-xs font-bold text-white">
                          {item.rank}
                        </span>
                        <div>
                          <div className="flex items-center gap-1.5 font-bold text-slate-900">
                            {item.direction === "up" ? (
                              <TrendingUp className="h-3.5 w-3.5 text-amber-600" />
                            ) : (
                              <TrendingDown className="h-3.5 w-3.5 text-rose-600" />
                            )}
                            <span>{item.label}</span>
                            <span className="font-mono text-[10px] font-normal text-slate-400">
                              ({item.metric_id})
                            </span>
                          </div>
                          <p className="mt-0.5 text-slate-600">{item.reason}</p>
                        </div>
                      </div>
                      <div className="shrink-0 font-mono text-sm font-bold text-slate-900">
                        {item.latest_value?.toLocaleString()} {item.unit}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Charts */}
            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-bold text-slate-900">
                  일별 접속 유저(DAU) 추이
                </h3>
                <p className="mb-3 text-xs text-slate-500">
                  단위: 명 (UTC 고유 접속자 · 리텐션 지표 아님)
                </p>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={snapshot.daily_series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="utc_date" tick={{ fontSize: 11 }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Line
                        type="monotone"
                        dataKey="dau"
                        name="DAU (명)"
                        stroke="#2563eb"
                        strokeWidth={2.5}
                        dot={{ r: 3.5 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h3 className="text-sm font-bold text-slate-900">
                  일별 재화 공급 · 소비량
                </h3>
                <p className="mb-3 text-xs text-slate-500">
                  단위: 재화량 (UTC 일별 합계)
                </p>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={snapshot.daily_series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="utc_date" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Bar dataKey="currency_supply" name="공급 (+)" fill="#059669" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="currency_sink" name="소비 (-)" fill="#d97706" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </section>

              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs xl:col-span-2">
                <h3 className="text-sm font-bold text-slate-900">
                  스테이지 실패율 (%) 및 일별 구매 금액 (USD) 추이
                </h3>
                <p className="mb-3 text-xs text-slate-500">
                  해당 영역 데이터가 없는 날은 표시되지 않습니다.
                </p>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={snapshot.daily_series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="utc_date" tick={{ fontSize: 11 }} />
                      <YAxis yAxisId="left" unit="%" tick={{ fontSize: 11 }} />
                      <YAxis yAxisId="right" orientation="right" unit="$" tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Line
                        yAxisId="left"
                        type="monotone"
                        dataKey="stage_failure_rate"
                        name="스테이지 실패율 (%)"
                        stroke="#e11d48"
                        strokeWidth={2.5}
                        connectNulls={false}
                      />
                      <Line
                        yAxisId="right"
                        type="monotone"
                        dataKey="purchase_amount_usd"
                        name="구매 금액 (USD, 점선)"
                        stroke="#0284c7"
                        strokeWidth={2}
                        strokeDasharray="5 4"
                        connectNulls={false}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </section>
            </div>

            {/* Claude Trend Summary Panel */}
            <section className="rounded-xl border border-indigo-200 bg-white p-5 shadow-xs">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Bot className="h-4 w-4 text-indigo-600" />
                    <h2 className="text-sm font-bold text-slate-900">
                      Claude 일일 동향 요약 (지표 ID·수치 코드 검증)
                    </h2>
                    {metadata?.cached && (
                      <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                        캐시 재사용 (추가 비용 0원)
                      </span>
                    )}
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    버튼을 누를 때만 호출되며(자동 예약 실행 없음), 인용된 지표 ID와 수치가 코드 집계값과 일치할 때만 표시됩니다.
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

                  {!briefing && (
                    <button
                      type="button"
                      disabled={generating || !aiStatus?.ready}
                      onClick={handleGenerateSummary}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {generating ? (
                        <>
                          <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                          요약 생성 중...
                        </>
                      ) : (
                        <>
                          <Sparkles className="h-3.5 w-3.5" />
                          Claude 동향 요약 생성
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>

              {!briefing && aiStatus && !aiStatus.ready && (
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

              {briefing && metadata && (
                <div className="mt-4 space-y-3 border-t border-slate-100 pt-4 text-xs">
                  <div className="rounded-lg border border-indigo-100 bg-indigo-50/40 p-3.5 text-sm text-slate-800">
                    {briefing.summary}
                  </div>

                  {briefing.notable_changes.length > 0 && (
                    <div className="space-y-2">
                      <div className="font-semibold text-slate-800">
                        주목할 변화 (지표 ID·수치 검증 통과)
                      </div>
                      {briefing.notable_changes.map((c, idx) => (
                        <div
                          key={`${c.metric_id}-${idx}`}
                          className="rounded-lg border border-slate-200 bg-slate-50/50 p-3"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded bg-indigo-100 px-2 py-0.5 font-mono font-semibold text-indigo-800">
                              {c.metric_id}
                            </span>
                            <span className="font-mono font-bold text-slate-900">
                              최근값: {c.latest_value}
                            </span>
                            {c.reference_value !== null && (
                              <span className="font-mono text-slate-500">
                                (기준값: {c.reference_value})
                              </span>
                            )}
                            <span className="text-[11px] text-emerald-700">
                              ✓ 수치 일치
                            </span>
                          </div>
                          <p className="mt-1 text-slate-700">
                            {c.change_description}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                    <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-3">
                      <div className="mb-1 font-semibold text-amber-900">
                        원인 가설 (단정 아님)
                      </div>
                      <ul className="list-disc space-y-1 pl-4 text-amber-950">
                        {briefing.cause_hypotheses.map((h) => (
                          <li key={h}>{h}</li>
                        ))}
                      </ul>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-white p-3">
                      <div className="mb-1 font-semibold text-slate-900">
                        확인할 일
                      </div>
                      <ul className="list-disc space-y-1 pl-4 text-slate-700">
                        {briefing.recommended_checks.map((ck) => (
                          <li key={ck}>{ck}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                    <span>{briefing.limitations.join(" · ")}</span>
                    <span className="font-mono">
                      {metadata.model} · in {metadata.input_tokens}/out{" "}
                      {metadata.output_tokens} · 약 {metadata.estimated_krw}원
                    </span>
                  </div>
                </div>
              )}
            </section>

            <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
                <ShieldCheck className="h-4 w-4 text-slate-600" />
                동향 해석 한계
              </div>
              <ul className="list-disc space-y-0.5 pl-5">
                {snapshot.limitations.map((lim) => (
                  <li key={lim}>{lim}</li>
                ))}
              </ul>
            </footer>
          </>
        )
      )}
    </main>
  );
}
