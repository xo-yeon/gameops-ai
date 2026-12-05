"use client";

import {
  AlertTriangle,
  ArrowRight,
  GitCompare,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  analyzeObservation,
  fetchFixtureInput,
  fetchReportComparison,
  fetchReportHistory,
} from "@/lib/api";
import type {
  ReportComparisonResponse,
  ReportSummaryItem,
} from "@/types/gameops";

const STATUS_PILL = {
  normal: "bg-emerald-100 text-emerald-800",
  review_needed: "bg-amber-100 text-amber-800",
  insufficient_data: "bg-slate-200 text-slate-700",
} as const;

const CHANGE_BADGE = {
  added: {
    label: "추가됨 (B에만 있음)",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
  },
  removed: {
    label: "사라짐 (A에만 있음)",
    cls: "bg-emerald-100 text-emerald-800 border-emerald-200",
  },
  persisted: {
    label: "유지됨 (A·B 모두)",
    cls: "bg-amber-100 text-amber-800 border-amber-200",
  },
} as const;

function CompareInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const paramA = searchParams.get("a") || "";
  const paramB = searchParams.get("b") || "";

  const [reports, setReports] = useState<ReportSummaryItem[]>([]);
  const [selectedA, setSelectedA] = useState(paramA);
  const [selectedB, setSelectedB] = useState(paramB);
  const [result, setComparison] = useState<ReportComparisonResponse | null>(
    null
  );
  const [loading, setLoading] = useState(false);
  const [bootingDemo, setBootingDemo] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const comparison =
    !loading && result?.report_a.report_id === paramA && result.report_b.report_id === paramB
      ? result
      : null;

  useEffect(() => {
    setSelectedA(paramA);
    setSelectedB(paramB);
  }, [paramA, paramB]);

  const loadList = useCallback(async () => {
    try {
      const list = await fetchReportHistory();
      setReports(list);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "리포트 목록을 불러오지 못했습니다."
      );
    }
  }, []);

  useEffect(() => {
    loadList();
  }, [loadList]);

  useEffect(() => {
    setComparison(null);
    setError(null);
    if (!paramA || !paramB) {
      setLoading(false);
      return;
    }
    let active = true;
    setLoading(true);
    fetchReportComparison(paramA, paramB)
      .then((res) => {
        if (active) setComparison(res);
      })
      .catch((err) => {
        if (active) {
          setComparison(null);
          setError(
            err instanceof Error ? err.message : "리포트 비교 요청 실패"
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [paramA, paramB]);

  const handleApply = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedA || !selectedB) return;
    router.replace(
      `/compare?a=${encodeURIComponent(selectedA)}&b=${encodeURIComponent(
        selectedB
      )}`
    );
  };

  const handleCompareSample01And02 = async () => {
    setBootingDemo(true);
    setError(null);
    try {
      const [obs1, obs2] = await Promise.all([
        fetchFixtureInput("01_normal_baseline"),
        fetchFixtureInput("02_activity_drop_supply_concentration"),
      ]);
      const [res1, res2] = await Promise.all([
        analyzeObservation(obs1),
        analyzeObservation(obs2),
      ]);
      await loadList();
      router.replace(
        `/compare?a=${encodeURIComponent(
          res1.report.report_id
        )}&b=${encodeURIComponent(res2.report.report_id)}`
      );
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "샘플 01 vs 02 비교 준비 실패"
      );
    } finally {
      setBootingDemo(false);
    }
  };

  return (
    <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <GitCompare className="h-4 w-4 text-blue-600" />
              <h1 className="text-base font-bold text-slate-900">
                리포트 비교 (Report Diff)
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              두 리포트(A 기준 · B 비교 대상)의 판정, 기간, 일별 지표, 이상 후보 변화(추가·사라짐·유지)를 나란히 대조합니다.
            </p>
          </div>

          <button
            type="button"
            disabled={bootingDemo}
            onClick={handleCompareSample01And02}
            className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50"
          >
            {bootingDemo ? (
              <RefreshCw className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Sparkles className="h-3.5 w-3.5" />
            )}
            샘플 01 vs 02 바로 비교
          </button>
        </div>

        <form
          onSubmit={handleApply}
          className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-4 md:grid-cols-[1fr_1fr_auto]"
        >
          <label className="space-y-1 text-xs">
            <span className="font-semibold text-slate-600">
              기준 리포트 A
            </span>
            <select
              value={selectedA}
              onChange={(e) => setSelectedA(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <option value="">리포트 A 선택...</option>
              {reports.map((r) => (
                <option key={r.report_id} value={r.report_id}>
                  {r.report_id} · [{r.status}] {r.dataset_label || "Uploaded"}
                </option>
              ))}
            </select>
          </label>

          <label className="space-y-1 text-xs">
            <span className="font-semibold text-slate-600">
              비교 리포트 B
            </span>
            <select
              value={selectedB}
              onChange={(e) => setSelectedB(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <option value="">리포트 B 선택...</option>
              {reports.map((r) => (
                <option key={r.report_id} value={r.report_id}>
                  {r.report_id} · [{r.status}] {r.dataset_label || "Uploaded"}
                </option>
              ))}
            </select>
          </label>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={!selectedA || !selectedB}
              className="w-full rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40 md:w-auto"
            >
              비교 실행
            </button>
          </div>
        </form>
      </section>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          {error}
        </div>
      )}

      {loading && (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          두 리포트를 비교하는 중입니다...
        </div>
      )}

      {!loading && !comparison && !error && (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-xs text-slate-600">
          위에서 두 리포트를 선택하거나 <strong>샘플 01 vs 02 바로 비교</strong> 버튼을 눌러 차이를 확인하세요.
        </div>
      )}

      {comparison && (
        <>
          {/* Context mismatch warnings */}
          {comparison.warnings.length > 0 && (
            <section className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-950">
              <div className="mb-1.5 flex items-center gap-1.5 font-semibold">
                <AlertTriangle className="h-4 w-4 text-amber-600" />
                비교 전제 차이 안내 (입력·버전·기간)
              </div>
              <ul className="list-disc space-y-1 pl-5">
                {comparison.warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </section>
          )}

          {/* Side-by-side Metadata Summary */}
          <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {[
              { tag: "기준 리포트 A", rep: comparison.report_a },
              { tag: "비교 리포트 B", rep: comparison.report_b },
            ].map(({ tag, rep }) => (
              <div
                key={tag}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase text-slate-500">
                    {tag}
                  </span>
                  <span
                    className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                      STATUS_PILL[rep.status]
                    }`}
                  >
                    {rep.status}
                  </span>
                </div>
                <div className="mt-2 flex items-center justify-between gap-2">
                  <span className="font-mono text-sm font-bold text-slate-900">
                    {rep.report_id}
                  </span>
                  <Link
                    href={`/reports/${encodeURIComponent(rep.report_id)}`}
                    className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:underline"
                  >
                    상세 열기
                    <ArrowRight className="h-3 w-3" />
                  </Link>
                </div>
                <p className="mt-1 text-xs font-medium text-slate-700">
                  {rep.dataset_label || "Uploaded Observation"}
                </p>
                <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-100 pt-3 text-[11px] text-slate-600">
                  <div>
                    완료 기간:{" "}
                    <strong>
                      {rep.observation_window.completed_utc_days}일
                    </strong>
                    {rep.observation_window.has_partial_day && " (+부분일자)"}
                  </div>
                  <div>
                    유효 이벤트:{" "}
                    <strong>{rep.observation_window.deduped_events}건</strong>
                  </div>
                  <div className="font-mono">엔진: {rep.engine_version}</div>
                  <div className="font-mono">
                    sha256: {rep.input_sha256.slice(0, 10)}…
                  </div>
                </div>
              </div>
            ))}
          </section>

          {/* Anomaly Candidate Diff */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-sm font-semibold text-slate-900">
              이상 후보 변화 ({comparison.anomaly_diffs.length}건)
            </h2>
            <p className="mt-0.5 text-xs text-slate-500">
              리포트 A 대비 리포트 B에서 추가됨 · 사라짐 · 유지된 이상 후보입니다.
            </p>

            {comparison.anomaly_diffs.length === 0 ? (
              <div className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50/60 p-4 text-xs text-emerald-800">
                두 리포트 모두 이상 후보가 없습니다.
              </div>
            ) : (
              <div className="mt-3 space-y-2.5">
                {comparison.anomaly_diffs.map((item) => {
                  const badge = CHANGE_BADGE[item.change];
                  return (
                    <div
                      key={item.category}
                      className="rounded-lg border border-slate-200 bg-slate-50/50 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${badge.cls}`}
                        >
                          {badge.label}
                        </span>
                        <span className="rounded bg-slate-200 px-2 py-0.5 font-mono text-[11px] text-slate-800">
                          {item.category}
                        </span>
                      </div>

                      <div className="mt-2.5 grid grid-cols-1 gap-2 md:grid-cols-2">
                        <div className="rounded border border-slate-200 bg-white p-2.5">
                          <div className="text-[11px] font-semibold text-slate-500">
                            리포트 A
                          </div>
                          {item.candidate_a ? (
                            <>
                              <div className="mt-0.5 font-semibold text-slate-900">
                                {item.candidate_a.title}
                              </div>
                              <div className="mt-0.5 text-slate-600">
                                {item.candidate_a.summary}
                              </div>
                            </>
                          ) : (
                            <div className="mt-0.5 text-slate-400">
                              검출 없음
                            </div>
                          )}
                        </div>

                        <div className="rounded border border-slate-200 bg-white p-2.5">
                          <div className="text-[11px] font-semibold text-slate-500">
                            리포트 B
                          </div>
                          {item.candidate_b ? (
                            <>
                              <div className="mt-0.5 font-semibold text-slate-900">
                                {item.candidate_b.title}
                              </div>
                              <div className="mt-0.5 text-slate-600">
                                {item.candidate_b.summary}
                              </div>
                            </>
                          ) : (
                            <div className="mt-0.5 text-slate-400">
                              검출 없음
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Daily Metrics Side-by-Side Diff Table */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-sm font-semibold text-slate-900">
              일별 UTC 지표 비교 (A vs B)
            </h2>
            <div className="mt-3 overflow-x-auto">
              <table className="w-full min-w-[820px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                    <th className="px-3 py-2 font-semibold">Day (A / B)</th>
                    <th className="px-3 py-2 text-right font-semibold">
                      DAU (A → B)
                    </th>
                    <th className="px-3 py-2 text-right font-semibold">
                      DAU 차이
                    </th>
                    <th className="px-3 py-2 text-right font-semibold">
                      공급 (A → B)
                    </th>
                    <th className="px-3 py-2 text-right font-semibold">
                      소비 (A → B)
                    </th>
                    <th className="px-3 py-2 text-right font-semibold">
                      Top-1 집중도 (A → B)
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 font-mono">
                  {comparison.daily_metric_diffs.map((row) => (
                    <tr key={row.day_index} className="hover:bg-slate-50">
                      <td className="px-3 py-2 text-slate-800">
                        Day {row.day_index}{" "}
                        <span className="text-[10px] text-slate-500">
                          ({row.utc_date_a || "-"}
                          {row.is_partial_a ? "*" : ""} /{" "}
                          {row.utc_date_b || "-"}
                          {row.is_partial_b ? "*" : ""})
                        </span>
                      </td>
                      <td className="px-3 py-2 text-right">
                        {row.dau_a ?? "-"} → {row.dau_b ?? "-"}
                      </td>
                      <td
                        className={`px-3 py-2 text-right font-semibold ${
                          row.dau_delta !== null && row.dau_delta < 0
                            ? "text-rose-700"
                            : row.dau_delta !== null && row.dau_delta > 0
                            ? "text-emerald-700"
                            : "text-slate-500"
                        }`}
                      >
                        {row.dau_delta === null
                          ? "-"
                          : `${row.dau_delta > 0 ? "+" : ""}${row.dau_delta}`}
                      </td>
                      <td className="px-3 py-2 text-right">
                        {row.supply_a?.toLocaleString() ?? "-"} →{" "}
                        {row.supply_b?.toLocaleString() ?? "-"}
                      </td>
                      <td className="px-3 py-2 text-right">
                        {row.sink_a?.toLocaleString() ?? "-"} →{" "}
                        {row.sink_b?.toLocaleString() ?? "-"}
                      </td>
                      <td className="px-3 py-2 text-right">
                        {row.top1_share_a !== null
                          ? `${(row.top1_share_a * 100).toFixed(1)}%`
                          : "-"}{" "}
                        →{" "}
                        {row.top1_share_b !== null
                          ? `${(row.top1_share_b * 100).toFixed(1)}%`
                          : "-"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
            <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
              <ShieldCheck className="h-4 w-4 text-slate-600" />
              비교 해석 경계
            </div>
            <p>{comparison.limitations.join(" ")}</p>
          </footer>
        </>
      )}
    </main>
  );
}

export default function ComparePage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto max-w-7xl px-4 py-12 text-center text-xs text-slate-500">
          비교 화면을 준비 중입니다...
        </main>
      }
    >
      <CompareInner />
    </Suspense>
  );
}
