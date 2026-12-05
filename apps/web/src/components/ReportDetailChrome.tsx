"use client";

import {
  AlertTriangle,
  ArrowLeft,
  BarChart3,
  Bot,
  Download,
  FileSearch,
  GitCompare,
  LayoutGrid,
  RefreshCw,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { STATUS_META } from "@/lib/labels";
import type { ReviewReport } from "@/types/gameops";

interface ChromeProps {
  reportId: string;
  report: ReviewReport | null;
  loading: boolean;
  notFound: boolean;
  error: string | null;
  children: React.ReactNode;
}

export function ReportDetailChrome({
  reportId,
  report,
  loading,
  notFound,
  error,
  children,
}: ChromeProps) {
  const pathname = usePathname();
  const basePath = `/reports/${encodeURIComponent(reportId)}`;

  const handleExportReport = () => {
    if (!report) return;
    const blob = new Blob([JSON.stringify(report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${report.report_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (loading) {
    return (
      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-sm text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          리포트({reportId})를 불러오는 중입니다...
        </div>
      </main>
    );
  }

  if (notFound) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16 sm:px-6">
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center shadow-xs">
          <AlertTriangle className="mx-auto h-8 w-8 text-amber-500" />
          <h1 className="mt-3 text-lg font-bold text-slate-900">
            리포트를 찾을 수 없습니다 (404)
          </h1>
          <p className="mt-1 text-xs text-slate-600">
            요청한 <code className="font-mono">{reportId}</code> 리포트가 저장되어 있지 않습니다.
          </p>
          <div className="mt-5 flex justify-center gap-2">
            <Link
              href="/reports"
              className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              리포트 이력으로
            </Link>
            <Link
              href="/data"
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              데이터 가져오기로 이동
            </Link>
          </div>
        </div>
      </main>
    );
  }

  if (error || !report) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-800">
          {error || "리포트를 표시할 수 없습니다."}
        </div>
      </main>
    );
  }

  const statusMeta = STATUS_META[report.status];
  const tabs = [
    { href: basePath, label: "개요", icon: LayoutGrid, exact: true },
    { href: `${basePath}/metrics`, label: "지표 차트와 표", icon: BarChart3, exact: false },
    {
      href: `${basePath}/anomalies`,
      label: `이상 후보·근거 (${report.anomaly_candidates.length})`,
      icon: FileSearch,
      exact: false,
    },
    { href: `${basePath}/briefing`, label: "AI 브리핑", icon: Bot, exact: false },
  ];

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/reports"
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-500 hover:text-slate-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              리포트 이력
            </Link>
            <span className="text-slate-300">/</span>
            <h1 className="text-base font-bold text-slate-900">
              {report.dataset_label || "관측 데이터 리포트"}
            </h1>
            <span
              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${statusMeta.badgeClass}`}
            >
              <span aria-hidden="true">{statusMeta.iconLabel}</span>
              {statusMeta.shortLabel}
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href={`/compare?a=${encodeURIComponent(report.report_id)}`}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <GitCompare className="h-3.5 w-3.5" />
              다른 리포트와 비교
            </Link>
            <button
              type="button"
              onClick={handleExportReport}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
            >
              <Download className="h-3.5 w-3.5" />
              JSON 내보내기
            </button>
          </div>
        </div>

        <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-500">
          <span>
            완료 기간 <strong>{report.observation_window.completed_utc_days}일</strong>
            {report.observation_window.has_partial_day && " (진행 중인 부분 일자 포함)"}
          </span>
          <span>
            유효 기록 <strong>{report.observation_window.deduped_events.toLocaleString()}건</strong>
          </span>
          <span className="font-mono text-slate-400">{report.report_id}</span>
        </div>

        {/* Sub-navigation tabs */}
        <nav
          aria-label="리포트 상세 메뉴"
          className="mt-4 flex flex-wrap gap-1.5 border-t border-slate-100 pt-3"
        >
          {tabs.map(({ href, label, icon: Icon, exact }) => {
            const active = exact ? pathname === href : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  active
                    ? "bg-slate-900 text-white"
                    : "bg-slate-100 text-slate-700 hover:bg-slate-200/80"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {label}
              </Link>
            );
          })}
        </nav>
      </div>

      {children}
    </main>
  );
}
