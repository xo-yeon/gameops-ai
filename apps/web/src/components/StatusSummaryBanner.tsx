"use client";

import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  Database,
  HelpCircle,
  ShieldAlert,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import type { ReviewReport } from "@/types/gameops";

const STATUS_META = {
  normal: {
    label: "정상 · 특이사항 없음",
    desc: "기준 완료 일자 대비 유의미한 이상 후보나 잔액 불일치가 발견되지 않았습니다.",
    badgeClass: "bg-emerald-50 text-emerald-800 border-emerald-200",
    barClass: "border-l-emerald-500",
    Icon: CheckCircle2,
  },
  review_needed: {
    label: "운영 검토 필요",
    desc: "활동·재화 변화 또는 데이터 품질 의심 항목이 검출되었습니다. 차트와 근거 기록을 확인하세요.",
    badgeClass: "bg-amber-50 text-amber-900 border-amber-300",
    barClass: "border-l-amber-500",
    Icon: AlertTriangle,
  },
  insufficient_data: {
    label: "자료 부족 · 판정 보류",
    desc: "완료된 UTC 관측 일수가 부족하여 기준 기간과 비교할 수 없습니다.",
    badgeClass: "bg-slate-100 text-slate-700 border-slate-300",
    barClass: "border-l-slate-400",
    Icon: HelpCircle,
  },
} as const;

export function StatusSummaryBanner({ report }: { report: ReviewReport }) {
  const [copied, setCopied] = useState(false);
  const [showTech, setShowTech] = useState(false);
  const meta = STATUS_META[report.status];
  const StatusIcon = meta.Icon;

  const retryCount = report.data_quality.transport_retry_duplicates.length;
  const bizDupCount = report.data_quality.business_reward_duplicates.length;
  const driftCount = report.data_quality.ledger_balance_mismatches.length;

  const copyRepro = () => {
    navigator.clipboard?.writeText(
      `report_id=${report.report_id} sha256=${report.input_sha256} engine=${report.engine_version}`
    );
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };

  return (
    <section
      className={`rounded-xl border border-slate-200 border-l-4 ${meta.barClass} bg-white p-5 shadow-xs`}
    >
      <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-bold ${meta.badgeClass}`}
            >
              <StatusIcon className="h-4 w-4" />
              {meta.label}
            </span>
            <span className="rounded-md bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
              출처: {report.input_source === "synthetic" ? "합성 데이터" : "허용 읽기 데이터"}
            </span>
          </div>
          <h2 className="text-base font-bold text-slate-900">
            {report.dataset_label || "관측 데이터 리포트"}
          </h2>
          <p className="text-xs text-slate-600">{meta.desc}</p>
        </div>

        <button
          type="button"
          onClick={() => setShowTech((v) => !v)}
          className="inline-flex shrink-0 items-center gap-1 self-start rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-600 hover:bg-slate-100"
        >
          재현 정보·원시 ID {showTech ? "접기" : "보기"}
          {showTech ? (
            <ChevronUp className="h-3.5 w-3.5" />
          ) : (
            <ChevronDown className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      {showTech && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-[11px] text-slate-600">
          <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono">
            <span>report_id: {report.report_id}</span>
            <span>sha256: {report.input_sha256.slice(0, 16)}…</span>
            <span>engine: {report.engine_version}</span>
            <span>UTC 기준: {report.epoch_start_utc || "tick-only"}</span>
          </div>
          <button
            type="button"
            onClick={copyRepro}
            className="inline-flex items-center gap-1 rounded border border-slate-200 bg-white px-2 py-0.5 text-[11px] text-slate-700 hover:bg-slate-100"
          >
            <Copy className="h-3 w-3" />
            {copied ? "복사됨" : "복사"}
          </button>
        </div>
      )}

      {/* Observation Window & Data Quality Summary */}
      <div className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-600">
            <Clock className="h-3.5 w-3.5" />
            관측 기간 (UTC)
          </div>
          <div className="mt-1 flex flex-wrap items-baseline gap-1.5">
            <span className="text-lg font-bold text-slate-900">
              완료 {report.observation_window.completed_utc_days}일
            </span>
            {report.observation_window.has_partial_day && (
              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900">
                + 부분 일자 ({report.observation_window.partial_day_utc})
              </span>
            )}
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            전체 {report.observation_window.total_events.toLocaleString()}건 중 유효{" "}
            {report.observation_window.deduped_events.toLocaleString()}건
          </div>
        </div>

        <div
          className={`rounded-lg border p-3 ${
            retryCount > 0
              ? "border-sky-200 bg-sky-50/60"
              : "border-slate-200 bg-slate-50/70"
          }`}
        >
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
            <Database className="h-3.5 w-3.5" />
            로그만 중복 (전송 재시도)
          </div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {retryCount}건
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            {retryCount > 0
              ? "최초 1건만 집계 반영됨"
              : "검출 없음"}
          </div>
        </div>

        <div
          className={`rounded-lg border p-3 ${
            bizDupCount > 0
              ? "border-rose-200 bg-rose-50/70"
              : "border-slate-200 bg-slate-50/70"
          }`}
        >
          <div className="flex items-center justify-between gap-1 text-xs font-medium text-slate-700">
            <span className="inline-flex items-center gap-1.5">
              <ShieldAlert className="h-3.5 w-3.5" />
              보상 중복 지급 의심
            </span>
            {bizDupCount > 0 && (
              <Link
                href={`/rewards?report_id=${encodeURIComponent(report.report_id)}`}
                className="text-[11px] font-semibold text-blue-600 hover:underline"
              >
                비교 검토
              </Link>
            )}
          </div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {bizDupCount}건
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            {bizDupCount > 0
              ? "단시간 별개 거래로 동일 보상 지급"
              : "검출 없음"}
          </div>
        </div>

        <div
          className={`rounded-lg border p-3 ${
            driftCount > 0
              ? "border-rose-200 bg-rose-50/70"
              : "border-slate-200 bg-slate-50/70"
          }`}
        >
          <div className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
            <AlertTriangle className="h-3.5 w-3.5" />
            잔액 기록 불일치
          </div>
          <div className="mt-1 text-lg font-bold text-slate-900">
            {driftCount}건
          </div>
          <div className="mt-0.5 text-[11px] text-slate-500">
            {driftCount > 0
              ? "직전 잔액 + 변동액 ≠ 거래 후 잔액"
              : "연속 거래 잔액 모두 일치"}
          </div>
        </div>
      </div>
    </section>
  );
}
