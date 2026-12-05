"use client";

import {
  AlertTriangle,
  ArrowRight,
  Database,
  FileSearch,
  LayoutDashboard,
  Play,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { DailyMetricsCharts } from "@/components/DailyMetricsCharts";
import { KpiSparklineCard } from "@/components/KpiSparklineCard";
import {
  analyzeObservation,
  fetchFixtureInput,
  fetchReportById,
  fetchReportHistory,
  getApiBaseUrl,
} from "@/lib/api";
import {
  CATEGORY_LABELS,
  SEVERITY_META,
  STATUS_META,
  sortCandidatesByPriority,
} from "@/lib/labels";
import type {
  DailyMetric,
  ReportSummaryItem,
  ReviewReport,
} from "@/types/gameops";

function formatDeltaPct(current: number, previous: number | null): string | null {
  if (previous === null) return null;
  if (previous === 0) {
    if (current === 0) return "변동 없음";
    return "+∞";
  }
  const pct = ((current - previous) / previous) * 100;
  const sign = pct > 0 ? "+" : "";
  return `${sign}${pct.toFixed(1)}%`;
}

export default function DashboardPage() {
  const router = useRouter();
  const [latestReport, setLatestReport] = useState<ReviewReport | null>(null);
  const [recentReports, setRecentReports] = useState<ReportSummaryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [bootingSample, setBootingSample] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchReportHistory()
      .then(async (list) => {
        if (!active) return;
        setRecentReports(list.slice(0, 5));
        if (list.length > 0) {
          const detail = await fetchReportById(list[0].report_id);
          if (active) setLatestReport(detail.report);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(
          `분석 서버(${getApiBaseUrl()})에 연결할 수 없습니다: ${
            err instanceof Error ? err.message : "Unknown error"
          }`
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleQuickSample = async () => {
    setBootingSample(true);
    setError(null);
    try {
      const obs = await fetchFixtureInput(
        "02_activity_drop_supply_concentration"
      );
      const res = await analyzeObservation(obs);
      setLatestReport(res.report);
      const list = await fetchReportHistory();
      setRecentReports(list.slice(0, 5));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "샘플 분석 실행에 실패했습니다."
      );
    } finally {
      setBootingSample(false);
    }
  };

  if (loading) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          최신 운영 대시보드를 불러오는 중입니다...
        </div>
      </main>
    );
  }

  const completedDays: DailyMetric[] = latestReport
    ? latestReport.daily_metrics.filter((d) => !d.is_partial)
    : [];
  const latestDay =
    completedDays.length > 0
      ? completedDays[completedDays.length - 1]
      : latestReport?.daily_metrics[latestReport.daily_metrics.length - 1] ?? null;
  const prevDay =
    completedDays.length > 1 ? completedDays[completedDays.length - 2] : null;

  const topCandidates = latestReport
    ? sortCandidatesByPriority(latestReport.anomaly_candidates).slice(0, 3)
    : [];

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 pb-14 sm:px-6">
      {/* Header */}
      <section className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2">
            <LayoutDashboard className="h-4 w-4 text-blue-600" />
            <h1 className="text-base font-bold text-slate-900">
              운영 현황 대시보드
            </h1>
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            가장 최근 분석 리포트의 핵심 지표 추이와 우선 확인 항목을 한눈에 보여줍니다.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Link
            href="/data"
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700"
          >
            <Database className="h-3.5 w-3.5" />
            데이터 가져오기
          </Link>
          <Link
            href="/reports"
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            전체 리포트 이력
          </Link>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800"
        >
          {error}
        </div>
      )}

      {!latestReport ? (
        <section className="rounded-xl border border-slate-200 bg-white p-10 text-center shadow-xs">
          <AlertTriangle className="mx-auto h-8 w-8 text-slate-400" />
          <h2 className="mt-3 text-sm font-bold text-slate-900">
            아직 분석된 리포트가 없습니다
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            데이터 가져오기 화면에서 샘플·JSON·game-data-lab 데이터를 분석하거나 아래 버튼으로 대표 샘플을 실행해 보세요.
          </p>
          <div className="mt-5 flex flex-wrap justify-center gap-2">
            <button
              type="button"
              disabled={bootingSample}
              onClick={handleQuickSample}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {bootingSample ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Play className="h-3.5 w-3.5" />
              )}
              대표 이상 샘플(02) 바로 분석
            </button>
            <Link
              href="/data"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              데이터 가져오기 열기
            </Link>
          </div>
        </section>
      ) : (
        <>
          {/* Latest Report Status Strip */}
          <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div className="space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                      STATUS_META[latestReport.status].badgeClass
                    }`}
                  >
                    <span aria-hidden="true">
                      {STATUS_META[latestReport.status].iconLabel}
                    </span>
                    {STATUS_META[latestReport.status].label}
                  </span>
                  <span className="text-sm font-bold text-slate-900">
                    {latestReport.dataset_label || "관측 데이터 리포트"}
                  </span>
                </div>
                <p className="text-xs text-slate-500">
                  완료 기간 {latestReport.observation_window.completed_utc_days}일 (UTC 기준)
                  {latestReport.observation_window.has_partial_day &&
                    ` · 부분 일자(${latestReport.observation_window.partial_day_utc})는 기준선 계산에서 제외`}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Link
                  href={`/reports/${encodeURIComponent(latestReport.report_id)}`}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  리포트 개요
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
                <Link
                  href={`/reports/${encodeURIComponent(
                    latestReport.report_id
                  )}/briefing`}
                  className="inline-flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
                >
                  AI 브리핑 보기
                </Link>
              </div>
            </div>
          </section>

          {/* Key Metric Cards with Sparklines */}
          {latestDay && (
            <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <KpiSparklineCard
                label="일일 접속 유저 (DAU)"
                unit="명"
                value={latestDay.dau.toLocaleString()}
                deltaText={formatDeltaPct(latestDay.dau, prevDay?.dau ?? null)}
                trend={
                  prevDay
                    ? latestDay.dau > prevDay.dau
                      ? "up"
                      : latestDay.dau < prevDay.dau
                      ? "down"
                      : "flat"
                    : null
                }
                subtitle={`${latestDay.utc_date} · 세션 ${latestDay.session_count.toLocaleString()}회`}
                sparkData={completedDays.map((d) => ({
                  label: d.utc_date,
                  value: d.dau,
                }))}
                strokeColor="#2563eb"
              />
              <KpiSparklineCard
                label="일별 재화 공급량"
                unit="재화"
                value={latestDay.currency_supply.toLocaleString()}
                deltaText={formatDeltaPct(
                  latestDay.currency_supply,
                  prevDay?.currency_supply ?? null
                )}
                trend={
                  prevDay
                    ? latestDay.currency_supply > prevDay.currency_supply
                      ? "up"
                      : latestDay.currency_supply < prevDay.currency_supply
                      ? "down"
                      : "flat"
                    : null
                }
                subtitle={`1인당 평균 ${latestDay.supply_per_active_user.toLocaleString()}`}
                sparkData={completedDays.map((d) => ({
                  label: d.utc_date,
                  value: d.currency_supply,
                }))}
                strokeColor="#059669"
              />
              <KpiSparklineCard
                label="일별 재화 소비량"
                unit="재화"
                value={latestDay.currency_sink.toLocaleString()}
                deltaText={formatDeltaPct(
                  latestDay.currency_sink,
                  prevDay?.currency_sink ?? null
                )}
                trend={
                  prevDay
                    ? latestDay.currency_sink > prevDay.currency_sink
                      ? "up"
                      : latestDay.currency_sink < prevDay.currency_sink
                      ? "down"
                      : "flat"
                    : null
                }
                subtitle={`순증감 ${
                  latestDay.net_currency_delta >= 0 ? "+" : ""
                }${latestDay.net_currency_delta.toLocaleString()}`}
                sparkData={completedDays.map((d) => ({
                  label: d.utc_date,
                  value: d.currency_sink,
                }))}
                strokeColor="#d97706"
              />
              <KpiSparklineCard
                label="상위 1명 공급 비중"
                unit="%"
                value={`${(latestDay.top1_user_supply_share * 100).toFixed(1)}%`}
                deltaText={
                  prevDay
                    ? `${
                        latestDay.top1_user_supply_share -
                          prevDay.top1_user_supply_share >=
                        0
                          ? "+"
                          : ""
                      }${(
                        (latestDay.top1_user_supply_share -
                          prevDay.top1_user_supply_share) *
                        100
                      ).toFixed(1)}%p`
                    : null
                }
                trend={
                  prevDay
                    ? latestDay.top1_user_supply_share >
                      prevDay.top1_user_supply_share
                      ? "up"
                      : latestDay.top1_user_supply_share <
                        prevDay.top1_user_supply_share
                      ? "down"
                      : "flat"
                    : null
                }
                subtitle={
                  latestDay.top1_user_id
                    ? `최대 수령 유저: ${latestDay.top1_user_id}`
                    : "공급 기록 없음"
                }
                sparkData={completedDays.map((d) => ({
                  label: d.utc_date,
                  value: Number((d.top1_user_supply_share * 100).toFixed(1)),
                }))}
                strokeColor="#7c3aed"
              />
            </section>
          )}

          {/* First to Check: Top 3 Priority Items */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <FileSearch className="h-4 w-4 text-amber-600" />
                <h2 className="text-sm font-bold text-slate-900">
                  먼저 확인할 것 (상위 {topCandidates.length}건)
                </h2>
              </div>
              <Link
                href={`/reports/${encodeURIComponent(
                  latestReport.report_id
                )}/anomalies`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:text-blue-700"
              >
                이상 후보 전체 ({latestReport.anomaly_candidates.length}건)
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {topCandidates.length === 0 ? (
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-800">
                현재 최신 리포트에서 우선 검토가 필요한 이상 후보가 없습니다.
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                {topCandidates.map((cand) => {
                  const sev = SEVERITY_META[cand.severity];
                  return (
                    <div
                      key={cand.candidate_id}
                      className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4"
                    >
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${sev.badgeClass}`}
                          >
                            <span aria-hidden="true">{sev.symbol}</span>
                            {sev.label}
                          </span>
                          <span className="rounded bg-slate-200/80 px-2 py-0.5 text-[10px] font-medium text-slate-700">
                            {CATEGORY_LABELS[cand.category]}
                          </span>
                        </div>
                        <h3 className="text-xs font-bold text-slate-900">
                          {cand.title}
                        </h3>
                        <p className="line-clamp-3 text-xs text-slate-600">
                          {cand.summary}
                        </p>
                      </div>

                      <div className="mt-3 flex items-center justify-between border-t border-slate-200/70 pt-2.5 text-[11px]">
                        <span className="text-slate-500">
                          근거 기록 {cand.evidence_event_ids.length}건
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            router.push(
                              `/reports/${encodeURIComponent(
                                latestReport.report_id
                              )}/anomalies?candidate=${encodeURIComponent(
                                cand.candidate_id
                              )}`
                            )
                          }
                          className="inline-flex items-center gap-1 font-semibold text-blue-600 hover:text-blue-700"
                        >
                          근거 확인
                          <ArrowRight className="h-3 w-3" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Trend Charts */}
          <DailyMetricsCharts
            dailyMetrics={latestReport.daily_metrics}
            anomalyCandidates={latestReport.anomaly_candidates}
            reportId={latestReport.report_id}
          />

          {/* Recent Reports Quick Switch */}
          {recentReports.length > 1 && (
            <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-900">
                  최근 분석 리포트 바로가기
                </h2>
                <Link
                  href="/reports"
                  className="text-xs font-medium text-blue-600 hover:underline"
                >
                  전체 보기
                </Link>
              </div>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {recentReports.map((item) => (
                  <Link
                    key={item.report_id}
                    href={`/reports/${encodeURIComponent(item.report_id)}`}
                    className="rounded-lg border border-slate-200 bg-slate-50/40 p-3 text-xs transition hover:border-blue-400 hover:bg-white"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-semibold text-slate-800">
                        {item.dataset_label || "관측 리포트"}
                      </span>
                      <span
                        className={`shrink-0 rounded border px-1.5 py-0.5 text-[10px] font-semibold ${
                          STATUS_META[item.status].badgeClass
                        }`}
                      >
                        {STATUS_META[item.status].shortLabel}
                      </span>
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                      <span>
                        이상 후보 {item.anomaly_count}건 · 검토 {item.triage_count}건
                      </span>
                      <span className="font-mono">
                        {item.generated_at_utc.slice(0, 10)}
                      </span>
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          )}
        </>
      )}

      <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
        <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
          <ShieldCheck className="h-4 w-4 text-slate-600" />
          해석 원칙 안내
        </div>
        <p>
          일일 활동 유저(DAU)는 UTC 하루 고유 접속자 수이며 리텐션이나 이탈 원인의 증명이 아닙니다. 재화 공급 증가 역시 가격 인플레이션의 확정이 아닙니다.
        </p>
      </footer>
    </main>
  );
}
