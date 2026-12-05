"use client";

import {
  AlertCircle,
  CheckCircle2,
  Coins,
  Lock,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { fetchAiUsage, getApiBaseUrl } from "@/lib/api";
import type { AiUsageResponse } from "@/types/gameops";

const LEDGER_STATUS_LABEL: Record<
  string,
  { label: string; cls: string; symbol: string }
> = {
  succeeded: {
    label: "성공",
    cls: "bg-emerald-100 text-emerald-800 border-emerald-200",
    symbol: "✓",
  },
  reserved: {
    label: "예약 중(미완료)",
    cls: "bg-amber-100 text-amber-900 border-amber-200",
    symbol: "…",
  },
  timeout: {
    label: "시간 초과(예약 유지)",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
    symbol: "!",
  },
  citation_failed: {
    label: "인용 검증 실패",
    cls: "bg-amber-100 text-amber-900 border-amber-200",
    symbol: "✕",
  },
  refusal: {
    label: "모델 거절",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
    symbol: "✕",
  },
  max_tokens: {
    label: "토큰 상한 도달",
    cls: "bg-amber-100 text-amber-900 border-amber-200",
    symbol: "!",
  },
  failed: {
    label: "호출 실패",
    cls: "bg-rose-100 text-rose-800 border-rose-200",
    symbol: "✕",
  },
};

export default function AiUsagePage() {
  const [data, setData] = useState<AiUsageResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    fetchAiUsage({ limit: 100 })
      .then((res) => setData(res))
      .catch((err) =>
        setError(
          `AI 사용량 정보를 불러오지 못했습니다(${getApiBaseUrl()}): ${
            err instanceof Error ? err.message : "Unknown error"
          }`
        )
      )
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const status = data?.ai_status;
  const budget = status?.budget;
  const usedPct =
    budget && budget.monthly_cap_krw > 0
      ? Math.min(100, (budget.month_spent_krw / budget.monthly_cap_krw) * 100)
      : 0;

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <Coins className="h-4 w-4 text-amber-600" />
              <h1 className="text-base font-bold text-slate-900">
                AI 사용량 및 호출 원장
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              월 한도({(budget?.monthly_cap_krw ?? 10000).toLocaleString()}원) 대비 추정 누적 사용액과 모든 모델 호출 예약·정산 기록을 확인합니다. 한도 도달 시 AI 호출이 자동 비활성화됩니다.
            </p>
          </div>
          <button
            type="button"
            onClick={load}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            새로고침
          </button>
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

      {loading && !data ? (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          AI 원장 데이터를 불러오는 중입니다...
        </div>
      ) : (
        data &&
        status &&
        budget && (
          <>
            {/* Summary cards */}
            <section className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="text-xs text-slate-500">
                  이번 달 추정 사용액 (UTC {budget.utc_month})
                </div>
                <div className="mt-2 flex items-baseline gap-1.5">
                  <span className="font-mono text-2xl font-bold text-slate-900">
                    {budget.month_spent_krw.toLocaleString()}원
                  </span>
                  <span className="text-xs text-slate-500">
                    / {budget.monthly_cap_krw.toLocaleString()}원
                  </span>
                </div>
                <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                  <div
                    className={`h-full rounded-full transition-all ${
                      usedPct >= 85
                        ? "bg-rose-500"
                        : usedPct >= 50
                        ? "bg-amber-500"
                        : "bg-blue-600"
                    }`}
                    style={{ width: `${usedPct}%` }}
                  />
                </div>
                <div className="mt-1.5 flex items-center justify-between text-[11px] text-slate-500">
                  <span>사용률 {usedPct.toFixed(1)}%</span>
                  <span>
                    잔여 추정 {budget.month_remaining_krw.toLocaleString()}원
                  </span>
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="text-xs text-slate-500">호출 설정 및 상태</div>
                <div className="mt-2 flex items-center gap-2">
                  {status.ready ? (
                    <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      호출 가능
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-full border border-slate-300 bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
                      <Lock className="h-3.5 w-3.5" />
                      호출 비활성
                    </span>
                  )}
                </div>
                <div className="mt-2 space-y-1 text-xs text-slate-600">
                  <div>
                    모델: <strong className="font-mono">{status.model}</strong>
                  </div>
                  <div>
                    API 키: {status.key_configured ? "설정됨 (값 비공개)" : "미설정"}
                  </div>
                  {status.reason && (
                    <p className="text-[11px] text-slate-500">{status.reason}</p>
                  )}
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="text-xs text-slate-500">이번 달 호출 건수</div>
                <div className="mt-2 flex items-baseline gap-2">
                  <span className="font-mono text-2xl font-bold text-slate-900">
                    {data.total_calls_in_month}건
                  </span>
                  <span className="text-xs text-emerald-700">
                    성공 {data.succeeded_calls_in_month}건
                  </span>
                </div>
                <div className="mt-2 space-y-1 text-[11px] text-slate-500">
                  <div>적용 환율(보수 추정): 1 USD = {budget.usd_krw_rate.toLocaleString()}원</div>
                  <div>버튼 클릭 호출만 허용 · 자동 재시도 및 자동 fallback 없음</div>
                </div>
              </div>
            </section>

            {/* Ledger table */}
            <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs">
              <div className="border-b border-slate-100 px-5 py-3.5">
                <h2 className="text-sm font-semibold text-slate-900">
                  호출 원장 기록 (최근 {data.ledger.length}건)
                </h2>
                <p className="text-xs text-slate-500">
                  사용량이 불명확한 타임아웃·중단 건은 보수적 안전을 위해 사전 예약액이 월 사용액에 유지됩니다.
                </p>
              </div>

              {data.ledger.length === 0 ? (
                <div className="p-10 text-center text-xs text-slate-500">
                  아직 AI 호출 원장 기록이 없습니다. (실제 호출 0건 · 추정 비용 0원)
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[820px] border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                        <th className="px-3 py-2.5 font-semibold">시각 (UTC)</th>
                        <th className="px-3 py-2.5 font-semibold">대상 ID</th>
                        <th className="px-3 py-2.5 font-semibold">상태</th>
                        <th className="px-3 py-2.5 font-semibold">모델 / 프롬프트</th>
                        <th className="px-3 py-2.5 text-right font-semibold">
                          토큰 (입력/출력)
                        </th>
                        <th className="px-3 py-2.5 text-right font-semibold">
                          사전 예약액
                        </th>
                        <th className="px-3 py-2.5 text-right font-semibold">
                          반영 추정액
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {data.ledger.map((row) => {
                        const badge = LEDGER_STATUS_LABEL[row.status] ?? {
                          label: row.status,
                          cls: "bg-slate-100 text-slate-700 border-slate-200",
                          symbol: "•",
                        };
                        const isReportLink = row.report_id.startsWith("RPT-");
                        return (
                          <tr key={row.id} className="hover:bg-slate-50/70">
                            <td className="px-3 py-2.5 font-mono text-slate-600">
                              {row.called_at_utc}
                            </td>
                            <td className="px-3 py-2.5 font-mono">
                              {isReportLink ? (
                                <Link
                                  href={`/reports/${encodeURIComponent(
                                    row.report_id
                                  )}/briefing`}
                                  className="font-semibold text-blue-600 hover:underline"
                                >
                                  {row.report_id}
                                </Link>
                              ) : (
                                <span className="text-slate-700">
                                  {row.report_id}
                                </span>
                              )}
                            </td>
                            <td className="px-3 py-2.5">
                              <span
                                className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${badge.cls}`}
                              >
                                <span aria-hidden="true">{badge.symbol}</span>
                                {badge.label}
                              </span>
                              {row.error_code && (
                                <div className="mt-0.5 font-mono text-[10px] text-slate-400">
                                  {row.error_code}
                                </div>
                              )}
                            </td>
                            <td className="px-3 py-2.5 font-mono text-[11px] text-slate-600">
                              {row.model}
                              <span className="ml-1 text-slate-400">
                                ({row.prompt_version})
                              </span>
                            </td>
                            <td className="px-3 py-2.5 text-right font-mono text-slate-700">
                              {row.input_tokens !== null &&
                              row.output_tokens !== null
                                ? `${row.input_tokens.toLocaleString()} / ${row.output_tokens.toLocaleString()}`
                                : "미확인"}
                            </td>
                            <td className="px-3 py-2.5 text-right font-mono text-slate-500">
                              {row.reserved_krw.toLocaleString()}원
                            </td>
                            <td className="px-3 py-2.5 text-right font-mono font-semibold text-slate-900">
                              {row.effective_krw.toLocaleString()}원
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
              <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
                <ShieldCheck className="h-4 w-4 text-slate-600" />
                예산 및 청구 안내
              </div>
              <p>
                표시된 금액은 토큰 단가와 보수 환율 기반 추정치입니다. 실제 카드 청구는 공급자 콘솔 요금·세금·환율에 따르며, 유료 호출 전 공급자 콘솔의 월 지출 한도와 자동 충전 해제를 별도로 확인해야 합니다.
              </p>
            </footer>
          </>
        )
      )}
    </main>
  );
}
