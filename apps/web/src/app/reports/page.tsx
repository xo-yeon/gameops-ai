"use client";

import {
  ArrowRight,
  GitCompare,
  History,
  RefreshCw,
  Search,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { fetchReportHistory, getApiBaseUrl } from "@/lib/api";
import type { ReportStatus, ReportSummaryItem } from "@/types/gameops";

const STATUS_OPTIONS: { value: "" | ReportStatus; label: string }[] = [
  { value: "", label: "전체" },
  { value: "normal", label: "정상 (normal)" },
  { value: "review_needed", label: "검토 필요 (review_needed)" },
  { value: "insufficient_data", label: "정보 부족 (insufficient_data)" },
];

const STATUS_PILL = {
  normal: "bg-emerald-100 text-emerald-800",
  review_needed: "bg-amber-100 text-amber-800",
  insufficient_data: "bg-slate-200 text-slate-700",
} as const;

export default function ReportsListPage() {
  const router = useRouter();
  const [statusFilter, setStatusFilter] = useState<"" | ReportStatus>("");
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<{
    status: typeof statusFilter;
    query: string;
    items: ReportSummaryItem[];
    error?: string;
  } | null>(null);
  const [selectedForCompare, setSelectedForCompare] = useState<string[]>([]);

  const current = result?.status === statusFilter && result.query === query ? result : null;
  const items = current?.items ?? [];
  const error = current?.error;

  useEffect(() => {
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const items = await fetchReportHistory({
          status: statusFilter || undefined,
          q: query || undefined,
          signal: controller.signal,
        });
        if (!controller.signal.aborted) {
          setResult({ status: statusFilter, query, items });
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setResult({
            status: statusFilter,
            query,
            items: [],
            error: `이력을 불러올 수 없습니다(${getApiBaseUrl()}): ${
              err instanceof Error ? err.message : "Unknown error"
            }`,
          });
        }
      }
    }, 150);
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [statusFilter, query]);

  const toggleCompare = (reportId: string) => {
    setSelectedForCompare((prev) => {
      if (prev.includes(reportId)) return prev.filter((id) => id !== reportId);
      if (prev.length >= 2) return [prev[1], reportId];
      return [...prev, reportId];
    });
  };

  const handleGoCompare = () => {
    if (selectedForCompare.length !== 2) return;
    const [a, b] = selectedForCompare;
    router.push(
      `/compare?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`
    );
  };

  return (
    <main className="mx-auto max-w-7xl space-y-5 px-4 py-6 sm:px-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <History className="h-4 w-4 text-slate-700" />
              <h1 className="text-base font-bold text-slate-900">
                검토 리포트 이력
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              DB에 저장된 모든 결정적 분석 리포트를 판정 상태·자료 이름으로 필터링하거나 2개를 선택해 비교합니다.
            </p>
          </div>

          <div className="flex items-center gap-2">
            {selectedForCompare.length > 0 && (
              <button
                type="button"
                disabled={selectedForCompare.length !== 2}
                onClick={handleGoCompare}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-40"
              >
                <GitCompare className="h-3.5 w-3.5" />
                선택 비교 ({selectedForCompare.length}/2)
              </button>
            )}
            <Link
              href="/data"
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              데이터 가져오기
            </Link>
          </div>
        </div>

        {/* Filters */}
        <div className="mt-4 flex flex-col gap-3 border-t border-slate-100 pt-4 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {STATUS_OPTIONS.map((opt) => (
              <button
                key={opt.value || "all"}
                type="button"
                onClick={() => setStatusFilter(opt.value)}
                className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                  statusFilter === opt.value
                    ? "border-blue-600 bg-blue-600 text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div className="relative w-full md:w-72">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="자료 이름 또는 report_id 검색..."
              className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 focus:border-blue-500 focus:outline-none"
            />
          </div>
        </div>
      </section>

      {error ? (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          {error}
        </div>
      ) : !current ? (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          리포트 목록을 불러오는 중입니다...
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center">
          <p className="text-sm font-medium text-slate-700">
            조건에 맞는 리포트가 없습니다.
          </p>
          <p className="mt-1 text-xs text-slate-500">
            필터를 초기화하거나 워크벤치에서 새 관측 데이터를 분석해 보세요.
          </p>
          <Link
            href="/data"
            className="mt-4 inline-flex items-center gap-1 rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            데이터 가져오기로 이동
          </Link>
        </div>
      ) : (
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                  <th className="w-12 px-3 py-2.5 text-center font-semibold">
                    비교
                  </th>
                  <th className="px-3 py-2.5 font-semibold">Report ID</th>
                  <th className="px-3 py-2.5 font-semibold">자료 이름</th>
                  <th className="px-3 py-2.5 font-semibold">판정</th>
                  <th className="px-3 py-2.5 text-right font-semibold">이상 후보</th>
                  <th className="px-3 py-2.5 text-right font-semibold">검토 기록</th>
                  <th className="px-3 py-2.5 font-semibold">생성 시각 (UTC)</th>
                  <th className="px-3 py-2.5 text-right font-semibold">상세</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {items.map((item) => {
                  const checked = selectedForCompare.includes(item.report_id);
                  return (
                    <tr
                      key={item.report_id}
                      className={
                        checked ? "bg-blue-50/50" : "hover:bg-slate-50/70"
                      }
                    >
                      <td className="px-3 py-3 text-center">
                        <input
                          type="checkbox"
                          checked={checked}
                          onChange={() => toggleCompare(item.report_id)}
                          aria-label={`${item.report_id} 비교 선택`}
                          className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600"
                        />
                      </td>
                      <td className="px-3 py-3 font-mono font-semibold text-slate-900">
                        <Link
                          href={`/reports/${encodeURIComponent(item.report_id)}`}
                          className="hover:text-blue-600 hover:underline"
                        >
                          {item.report_id}
                        </Link>
                      </td>
                      <td className="max-w-xs truncate px-3 py-3 font-medium text-slate-700">
                        {item.dataset_label || "Uploaded Observation"}
                      </td>
                      <td className="px-3 py-3">
                        <span
                          className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                            STATUS_PILL[item.status]
                          }`}
                        >
                          {item.status}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-slate-800">
                        {item.anomaly_count}
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-slate-700">
                        {item.triage_count}
                      </td>
                      <td className="px-3 py-3 font-mono text-slate-500">
                        {item.generated_at_utc}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <Link
                          href={`/reports/${encodeURIComponent(item.report_id)}`}
                          className="inline-flex items-center gap-1 font-medium text-blue-600 hover:text-blue-700"
                        >
                          열기
                          <ArrowRight className="h-3 w-3" />
                        </Link>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </main>
  );
}
