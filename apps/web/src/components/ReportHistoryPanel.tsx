"use client";

import { History } from "lucide-react";
import type { ReportSummaryItem } from "@/types/gameops";

const STATUS_PILL = {
  normal: "bg-emerald-100 text-emerald-800",
  review_needed: "bg-amber-100 text-amber-800",
  insufficient_data: "bg-slate-200 text-slate-700",
} as const;

export function ReportHistoryPanel({
  items,
  activeReportId,
  onSelectReport,
}: {
  items: ReportSummaryItem[];
  activeReportId: string | null;
  onSelectReport: (reportId: string) => void;
}) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-3 flex items-center gap-2">
        <History className="h-4 w-4 text-slate-600" />
        <h3 className="text-sm font-semibold text-slate-900">
          DB 저장 리포트 이력 ({items.length})
        </h3>
      </div>

      {items.length === 0 ? (
        <p className="text-xs text-slate-500">
          아직 분석·저장된 리포트가 없습니다. 위에서 시나리오를 선택하거나 JSON을 업로드하세요.
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-2 md:grid-cols-2 xl:grid-cols-3">
          {items.map((item) => (
            <button
              key={item.report_id}
              type="button"
              onClick={() => onSelectReport(item.report_id)}
              className={`rounded-lg border p-3 text-left transition ${
                activeReportId === item.report_id
                  ? "border-blue-600 bg-blue-50/50"
                  : "border-slate-200 bg-slate-50/40 hover:border-slate-300 hover:bg-slate-50"
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-slate-900">
                  {item.report_id}
                </span>
                <span
                  className={`rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                    STATUS_PILL[item.status]
                  }`}
                >
                  {item.status}
                </span>
              </div>
              <div className="mt-1 truncate text-xs font-medium text-slate-700">
                {item.dataset_label || "Uploaded Observation"}
              </div>
              <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                <span>
                  후보 {item.anomaly_count}건 · 검토 {item.triage_count}건
                </span>
                <span className="font-mono">{item.generated_at_utc.slice(0, 10)}</span>
              </div>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}
