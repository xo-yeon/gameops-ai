"use client";

import {
  ArrowRight,
  BarChart3,
  Bot,
  FileSearch,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { DailyMetricsCharts } from "@/components/DailyMetricsCharts";
import { ReportDetailChrome } from "@/components/ReportDetailChrome";
import { StatusSummaryBanner } from "@/components/StatusSummaryBanner";
import { useReportDetail } from "@/hooks/useReportDetail";
import {
  CATEGORY_LABELS,
  SEVERITY_META,
  sortCandidatesByPriority,
} from "@/lib/labels";

export default function ReportOverviewPage() {
  const params = useParams<{ id: string }>();
  const reportId = decodeURIComponent(params.id || "");
  const { report, triageRecords, loading, notFound, error } =
    useReportDetail(reportId);

  const basePath = `/reports/${encodeURIComponent(reportId)}`;
  const topCandidates = report
    ? sortCandidatesByPriority(report.anomaly_candidates).slice(0, 3)
    : [];

  return (
    <ReportDetailChrome
      reportId={reportId}
      report={report}
      loading={loading}
      notFound={notFound}
      error={error}
    >
      {report && (
        <>
          <StatusSummaryBanner report={report} />

          {/* Section shortcuts */}
          <section className="grid grid-cols-1 gap-3 md:grid-cols-3">
            <Link
              href={`${basePath}/metrics`}
              className="group rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-blue-400"
            >
              <div className="flex items-center justify-between">
                <BarChart3 className="h-4 w-4 text-blue-600" />
                <ArrowRight className="h-3.5 w-3.5 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-blue-600" />
              </div>
              <div className="mt-2 text-sm font-bold text-slate-900">
                지표 차트와 표
              </div>
              <p className="mt-0.5 text-xs text-slate-500">
                일별 접속자·재화 공급/소비 차트, 상위 유저 집중도 및 상세 수치 표
              </p>
            </Link>

            <Link
              href={`${basePath}/anomalies`}
              className="group rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-amber-400"
            >
              <div className="flex items-center justify-between">
                <FileSearch className="h-4 w-4 text-amber-600" />
                <ArrowRight className="h-3.5 w-3.5 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-amber-600" />
              </div>
              <div className="mt-2 text-sm font-bold text-slate-900">
                이상 후보 · 근거 · 검토 ({report.anomaly_candidates.length}건)
              </div>
              <p className="mt-0.5 text-xs text-slate-500">
                원시 근거 기록 대조 및 운영자 검토 기록 ({triageRecords.length}건 저장됨)
              </p>
            </Link>

            <Link
              href={`${basePath}/briefing`}
              className="group rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-indigo-400"
            >
              <div className="flex items-center justify-between">
                <Bot className="h-4 w-4 text-indigo-600" />
                <ArrowRight className="h-3.5 w-3.5 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-indigo-600" />
              </div>
              <div className="mt-2 text-sm font-bold text-slate-900">
                AI 브리핑
              </div>
              <p className="mt-0.5 text-xs text-slate-500">
                인용 검증이 적용된 Claude 요약·원인 가설·확인 항목 생성 및 조회
              </p>
            </Link>
          </section>

          {/* Chart preview first */}
          <DailyMetricsCharts
            dailyMetrics={report.daily_metrics}
            anomalyCandidates={report.anomaly_candidates}
            reportId={report.report_id}
          />

          {/* Priority candidates summary */}
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-bold text-slate-900">
                우선 확인할 이상 후보 ({topCandidates.length} /{" "}
                {report.anomaly_candidates.length}건)
              </h2>
              <Link
                href={`${basePath}/anomalies`}
                className="inline-flex items-center gap-1 text-xs font-semibold text-blue-600 hover:underline"
              >
                전체 후보·근거 보기
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {topCandidates.length === 0 ? (
              <div className="rounded-lg border border-emerald-200 bg-emerald-50/70 p-4 text-xs text-emerald-800">
                이 리포트에서 검출된 이상 후보가 없습니다.
              </div>
            ) : (
              <div className="space-y-2.5">
                {topCandidates.map((cand) => {
                  const sev = SEVERITY_META[cand.severity];
                  return (
                    <div
                      key={cand.candidate_id}
                      className="flex flex-col gap-2 rounded-lg border border-slate-200 bg-slate-50/50 p-3.5 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="space-y-1">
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
                          <span className="text-xs font-bold text-slate-900">
                            {cand.title}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600">{cand.summary}</p>
                      </div>
                      <Link
                        href={`${basePath}/anomalies?candidate=${encodeURIComponent(
                          cand.candidate_id
                        )}`}
                        className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:border-blue-500 hover:text-blue-600"
                      >
                        근거·검토 열기
                        <ArrowRight className="h-3 w-3" />
                      </Link>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
            <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-slate-800">
              <ShieldCheck className="h-4 w-4 text-slate-600" />
              해석 경계 및 한계 안내
            </div>
            <ul className="list-disc space-y-1 pl-5">
              {report.limitations.map((lim) => (
                <li key={lim}>{lim}</li>
              ))}
            </ul>
          </footer>
        </>
      )}
    </ReportDetailChrome>
  );
}
