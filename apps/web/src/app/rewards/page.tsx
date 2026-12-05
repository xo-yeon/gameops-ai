"use client";

import {
  AlertCircle,
  CheckCircle2,
  Clock,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import {
  fetchReportHistory,
  fetchRewardCases,
  seedRewardSample,
  submitRewardVerdict,
} from "@/lib/api";
import type {
  ReportSummaryItem,
  RewardCasesResponse,
  RewardReviewCase,
  RewardVerdict,
} from "@/types/gameops";

const VERDICT_META: Record<
  RewardVerdict,
  {
    label: string;
    symbol: string;
    shortDesc: string;
    badgeCls: string;
    generalMapLabel: string;
  }
> = {
  normal_grant: {
    label: "정상 지급",
    symbol: "✓",
    shortDesc: "서로 다른 시점의 정상적인 별개 보상 지급",
    badgeCls: "bg-emerald-100 text-emerald-800 border-emerald-200",
    generalMapLabel: "일반 판정 대응: 오탐/정상 (false_positive)",
  },
  log_duplicate_only: {
    label: "로그만 중복",
    symbol: "≡",
    shortDesc: "동일 거래 ID 재전송 · 실제 잔액은 1회만 증가",
    badgeCls: "bg-sky-100 text-sky-900 border-sky-200",
    generalMapLabel: "일반 판정 대응: 수집 버그 (ingestion_bug)",
  },
  actual_duplicate_grant: {
    label: "실제 중복 지급",
    symbol: "▲",
    shortDesc: "서로 다른 거래 ID · 단시간 내 잔액 2회 누적",
    badgeCls: "bg-rose-100 text-rose-800 border-rose-200",
    generalMapLabel: "일반 판정 대응: 추가 조사 필요 (needs_investigation)",
  },
  insufficient_record: {
    label: "기록 부족",
    symbol: "?",
    shortDesc: "직전 잔액 누락 또는 잔액 불일치로 판단 불가",
    badgeCls: "bg-amber-100 text-amber-900 border-amber-300",
    generalMapLabel: "일반 판정 대응: 추가 조사 필요 (needs_investigation)",
  },
};

const ALL_VERDICTS: RewardVerdict[] = [
  "actual_duplicate_grant",
  "insufficient_record",
  "log_duplicate_only",
  "normal_grant",
];

function formatGap(seconds: number): string {
  if (seconds < 60) return `${seconds}초`;
  if (seconds < 3600) {
    const m = Math.floor(seconds / 60);
    const s = seconds % 60;
    return s > 0 ? `${m}분 ${s}초` : `${m}분`;
  }
  const h = (seconds / 3600).toFixed(1);
  return `약 ${h}시간 (${seconds.toLocaleString()}초)`;
}

function RewardsInner() {
  const searchParams = useSearchParams();
  const initialReportId = searchParams.get("report_id") || "";

  const [reports, setReports] = useState<ReportSummaryItem[]>([]);
  const [selectedReportId, setSelectedReportId] = useState(initialReportId);
  const [data, setData] = useState<RewardCasesResponse | null>(null);
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);

  const [verdict, setVerdict] = useState<RewardVerdict>("actual_duplicate_grant");
  const [reviewer, setReviewer] = useState("liveops-reviewer");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveMessage, setSaveMessage] = useState<string | null>(null);

  const loadCases = useCallback(async (reportId?: string) => {
    setLoading(true);
    setError(null);
    try {
      const [repList, caseRes] = await Promise.all([
        fetchReportHistory(),
        fetchRewardCases(reportId || undefined),
      ]);
      setReports(repList);
      setData(caseRes);
      if (caseRes.report_id) setSelectedReportId(caseRes.report_id);
      if (caseRes.cases.length > 0) {
        setSelectedCaseId((prev) =>
          prev && caseRes.cases.some((c) => c.case_id === prev)
            ? prev
            : caseRes.cases[0].case_id
        );
      } else {
        setSelectedCaseId(null);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "보상 중복 검토 데이터를 불러오지 못했습니다."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCases(initialReportId || undefined);
  }, [initialReportId, loadCases]);

  const activeCase: RewardReviewCase | null =
    data?.cases.find((c) => c.case_id === selectedCaseId) ??
    data?.cases[0] ??
    null;

  useEffect(() => {
    if (activeCase) {
      setVerdict(activeCase.suggested_classification);
      setNote("");
      setSaveMessage(null);
    }
  }, [activeCase?.case_id]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSeedSample = async () => {
    setSeeding(true);
    setError(null);
    try {
      const res = await seedRewardSample();
      setData(res);
      if (res.report_id) setSelectedReportId(res.report_id);
      if (res.cases.length > 0) setSelectedCaseId(res.cases[0].case_id);
      const repList = await fetchReportHistory();
      setReports(repList);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "4종 합성 예시 불러오기에 실패했습니다."
      );
    } finally {
      setSeeding(false);
    }
  };

  const handleSubmitVerdict = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeCase || !data?.report_id) return;
    setSaving(true);
    setError(null);
    setSaveMessage(null);
    try {
      const created = await submitRewardVerdict(activeCase.case_id, {
        report_id: data.report_id,
        verdict,
        reviewer_label: reviewer.trim() || "operator",
        note: note.trim(),
      });
      setData((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          cases: prev.cases.map((c) =>
            c.case_id === activeCase.case_id
              ? { ...c, verdicts: [created, ...c.verdicts] }
              : c
          ),
        };
      });
      setNote("");
      setSaveMessage(
        `판정(${VERDICT_META[created.verdict].label})이 저장되었습니다.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "판정 저장에 실패했습니다.");
    } finally {
      setSaving(false);
    }
  };

  const counts = ALL_VERDICTS.map((v) => ({
    verdict: v,
    count:
      data?.cases.filter((c) => c.suggested_classification === v).length ?? 0,
  }));

  return (
    <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 pb-14 sm:px-6">
      {/* Header & Controls */}
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-4 w-4 text-amber-600" />
              <h1 className="text-base font-bold text-slate-900">
                보상 중복 검토
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-600">
              동일 유저·출처의 두 보상 거래를 좌우로 비교하고 전후 거래 타임라인으로 실제 중복 지급 여부를 판정합니다.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="검토 대상 리포트 선택"
              value={selectedReportId}
              onChange={(e) => {
                setSelectedReportId(e.target.value);
                loadCases(e.target.value);
              }}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              <option value="">리포트 선택...</option>
              {reports.map((r) => (
                <option key={r.report_id} value={r.report_id}>
                  {r.dataset_label || r.report_id}
                </option>
              ))}
            </select>

            <button
              type="button"
              disabled={seeding}
              onClick={handleSeedSample}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {seeding ? (
                <RefreshCw className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Sparkles className="h-3.5 w-3.5" />
              )}
              4종 합성 예시 불러오기
            </button>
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

      {/* 4 Classification Summary Cards */}
      <section className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {counts.map(({ verdict: v, count }) => {
          const meta = VERDICT_META[v];
          return (
            <div
              key={v}
              className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${meta.badgeCls}`}
                >
                  <span aria-hidden="true">{meta.symbol}</span>
                  {meta.label}
                </span>
                <span className="font-mono text-lg font-bold text-slate-900">
                  {count}건
                </span>
              </div>
              <p className="mt-2 text-[11px] text-slate-500">{meta.shortDesc}</p>
            </div>
          );
        })}
      </section>

      {loading ? (
        <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-12 text-xs text-slate-500">
          <RefreshCw className="h-4 w-4 animate-spin" />
          보상 중복 검토 건을 불러오는 중입니다...
        </div>
      ) : !data || data.cases.length === 0 ? (
        <section className="rounded-xl border border-slate-200 bg-white p-10 text-center">
          <p className="text-sm font-semibold text-slate-800">
            선택된 리포트에 보상 중복 비교 대상이 없습니다.
          </p>
          <p className="mt-1 text-xs text-slate-500">
            상단의 <strong>4종 합성 예시 불러오기</strong> 버튼을 눌러 정상 지급 · 로그만 중복 · 실제 중복 지급 · 기록 부족 사례를 바로 비교해 보세요.
          </p>
        </section>
      ) : (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-[300px_1fr]">
          {/* Case List */}
          <aside className="space-y-2">
            <div className="px-1 text-xs font-semibold text-slate-600">
              비교 대상 ({data.cases.length}건)
            </div>
            {data.cases.map((c) => {
              const meta = VERDICT_META[c.suggested_classification];
              const isSelected = activeCase?.case_id === c.case_id;
              const latestVerdict = c.verdicts[0];
              return (
                <button
                  key={c.case_id}
                  type="button"
                  onClick={() => setSelectedCaseId(c.case_id)}
                  className={`block w-full rounded-xl border p-3.5 text-left transition ${
                    isSelected
                      ? "border-blue-600 bg-blue-50/40 ring-1 ring-blue-600"
                      : "border-slate-200 bg-white hover:border-slate-300"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-semibold ${meta.badgeCls}`}
                    >
                      <span aria-hidden="true">{meta.symbol}</span>
                      {meta.label}
                    </span>
                    <span className="font-mono text-[11px] text-slate-500">
                      {formatGap(c.tick_gap_seconds)} 차
                    </span>
                  </div>
                  <div className="mt-2 text-xs font-bold text-slate-900">
                    {c.user_id} · {c.source}
                  </div>
                  <div className="mt-0.5 flex items-center justify-between text-[11px] text-slate-600">
                    <span>
                      +{c.amount.toLocaleString()} {c.currency}
                    </span>
                    <span>
                      {c.same_transaction_id ? "동일 거래 ID" : "서로 다른 거래 ID"}
                    </span>
                  </div>
                  {latestVerdict && (
                    <div className="mt-2 inline-flex items-center gap-1 rounded bg-slate-900 px-2 py-0.5 text-[10px] font-semibold text-white">
                      <CheckCircle2 className="h-3 w-3" />
                      확정: {VERDICT_META[latestVerdict.verdict].label}
                    </div>
                  )}
                </button>
              );
            })}
          </aside>

          {/* Active Case Detail: Side-by-Side + Timeline + Verdict Form */}
          {activeCase && (
            <div className="space-y-5">
              {/* Auto-classification summary */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                        VERDICT_META[activeCase.suggested_classification].badgeCls
                      }`}
                    >
                      <span aria-hidden="true">
                        {VERDICT_META[activeCase.suggested_classification].symbol}
                      </span>
                      코드 예비 분류:{" "}
                      {VERDICT_META[activeCase.suggested_classification].label}
                    </span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                      {activeCase.balance_assessment}
                    </span>
                  </div>
                  {data.report_id && (
                    <Link
                      href={`/reports/${encodeURIComponent(data.report_id)}`}
                      className="text-xs font-medium text-blue-600 hover:underline"
                    >
                      원본 리포트 열기
                    </Link>
                  )}
                </div>
                <p className="mt-2.5 text-xs leading-relaxed text-slate-700">
                  {activeCase.classification_reason}
                </p>

                {/* Side-by-Side Comparison */}
                <div className="mt-4 overflow-x-auto">
                  <table className="w-full min-w-[540px] border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                        <th className="w-36 px-3 py-2 font-semibold">비교 항목</th>
                        <th className="px-3 py-2 font-semibold">거래 1 (선행)</th>
                        <th className="px-3 py-2 font-semibold">거래 2 (후행)</th>
                        <th className="px-3 py-2 font-semibold">대조 결과</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      <tr>
                        <td className="px-3 py-2 font-medium text-slate-600">유저</td>
                        <td className="px-3 py-2 font-mono">{activeCase.left_tx.user_id}</td>
                        <td className="px-3 py-2 font-mono">{activeCase.right_tx.user_id}</td>
                        <td className="px-3 py-2 text-slate-600">동일 유저</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-medium text-slate-600">보상 출처</td>
                        <td className="px-3 py-2 font-mono">{activeCase.left_tx.source}</td>
                        <td className="px-3 py-2 font-mono">{activeCase.right_tx.source}</td>
                        <td className="px-3 py-2 text-slate-600">동일 출처</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-medium text-slate-600">지급 금액</td>
                        <td className="px-3 py-2 font-mono font-semibold text-emerald-700">
                          +{activeCase.left_tx.delta.toLocaleString()} {activeCase.currency}
                        </td>
                        <td className="px-3 py-2 font-mono font-semibold text-emerald-700">
                          +{activeCase.right_tx.delta.toLocaleString()} {activeCase.currency}
                        </td>
                        <td className="px-3 py-2 text-slate-600">동일 금액</td>
                      </tr>
                      <tr>
                        <td className="px-3 py-2 font-medium text-slate-600">발생 시각</td>
                        <td className="px-3 py-2 font-mono text-[11px]">
                          {activeCase.left_tx.utc_time}
                        </td>
                        <td className="px-3 py-2 font-mono text-[11px]">
                          {activeCase.right_tx.utc_time}
                        </td>
                        <td className="px-3 py-2 font-semibold text-slate-900">
                          {formatGap(activeCase.tick_gap_seconds)} 차이
                        </td>
                      </tr>
                      <tr className="bg-slate-50/70">
                        <td className="px-3 py-2 font-medium text-slate-600">
                          transaction_id
                        </td>
                        <td className="px-3 py-2 font-mono text-[11px]">
                          {activeCase.left_tx.transaction_id}
                        </td>
                        <td className="px-3 py-2 font-mono text-[11px]">
                          {activeCase.right_tx.transaction_id}
                        </td>
                        <td className="px-3 py-2">
                          <span
                            className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                              activeCase.same_transaction_id
                                ? "bg-sky-100 text-sky-900"
                                : "bg-amber-100 text-amber-900"
                            }`}
                          >
                            {activeCase.same_transaction_id
                              ? "≡ 동일 ID (재전송)"
                              : "≠ 서로 다른 ID"}
                          </span>
                        </td>
                      </tr>
                      <tr className="bg-slate-50/70">
                        <td className="px-3 py-2 font-medium text-slate-600">
                          잔액 전 → 후
                        </td>
                        <td className="px-3 py-2 font-mono">
                          {activeCase.left_tx.balance_before !== null
                            ? activeCase.left_tx.balance_before.toLocaleString()
                            : "기록 없음"}{" "}
                          → <strong>{activeCase.left_tx.balance_after.toLocaleString()}</strong>
                        </td>
                        <td className="px-3 py-2 font-mono">
                          {activeCase.right_tx.balance_before !== null
                            ? activeCase.right_tx.balance_before.toLocaleString()
                            : "기록 없음"}{" "}
                          → <strong>{activeCase.right_tx.balance_after.toLocaleString()}</strong>
                        </td>
                        <td className="px-3 py-2 font-semibold text-slate-800">
                          {activeCase.balance_assessment}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </section>

              {/* User Transaction Timeline */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex items-center gap-2">
                  <Clock className="h-4 w-4 text-slate-600" />
                  <h2 className="text-sm font-bold text-slate-900">
                    유저({activeCase.user_id}) 전후 거래 타임라인 ({activeCase.timeline.length}건)
                  </h2>
                </div>

                <ol className="relative space-y-3 border-l-2 border-slate-200 pl-5">
                  {activeCase.timeline.map((item) => (
                    <li key={item.event_id} className="relative">
                      <span
                        className={`absolute -left-[25px] top-1.5 h-3 w-3 rounded-full border-2 border-white ${
                          item.is_highlighted ? "bg-blue-600" : "bg-slate-400"
                        }`}
                      />
                      <div
                        className={`rounded-lg border p-3 text-xs ${
                          item.is_highlighted
                            ? "border-blue-300 bg-blue-50/50"
                            : "border-slate-200 bg-slate-50/40"
                        }`}
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-[11px] text-slate-500">
                              {item.utc_time}
                            </span>
                            <span className="font-semibold text-slate-900">
                              {item.source}
                            </span>
                            {item.is_highlighted && (
                              <span className="rounded bg-blue-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                                비교 대상
                              </span>
                            )}
                            {item.flag && (
                              <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-900">
                                {item.flag}
                              </span>
                            )}
                          </div>
                          <div className="font-mono font-semibold">
                            <span
                              className={
                                item.delta >= 0
                                  ? "text-emerald-700"
                                  : "text-rose-700"
                              }
                            >
                              {item.delta >= 0 ? "+" : ""}
                              {item.delta.toLocaleString()} {item.currency}
                            </span>
                            <span className="ml-2 text-slate-500">
                              (잔액 {item.balance_after.toLocaleString()})
                            </span>
                          </div>
                        </div>
                        <div className="mt-1 font-mono text-[10px] text-slate-400">
                          tx: {item.transaction_id} · event: {item.event_id}
                        </div>
                      </div>
                    </li>
                  ))}
                </ol>
              </section>

              {/* Operator Verdict Form */}
              <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <h2 className="text-sm font-bold text-slate-900">
                  운영자 판정 기록
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  {data.verdict_mapping_note}
                </p>

                <form onSubmit={handleSubmitVerdict} className="mt-4 space-y-3">
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                    {ALL_VERDICTS.map((v) => {
                      const meta = VERDICT_META[v];
                      const active = verdict === v;
                      return (
                        <button
                          key={v}
                          type="button"
                          onClick={() => setVerdict(v)}
                          className={`rounded-lg border px-3 py-2 text-left text-xs font-semibold transition ${
                            active
                              ? "border-slate-900 bg-slate-900 text-white"
                              : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                          }`}
                        >
                          <span className="mr-1" aria-hidden="true">
                            {meta.symbol}
                          </span>
                          {meta.label}
                        </button>
                      );
                    })}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    {VERDICT_META[verdict].generalMapLabel}
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-[180px_1fr_auto]">
                    <input
                      type="text"
                      value={reviewer}
                      onChange={(e) => setReviewer(e.target.value)}
                      placeholder="검토자 이름"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-800"
                    />
                    <input
                      type="text"
                      value={note}
                      onChange={(e) => setNote(e.target.value)}
                      placeholder="판정 근거 메모 (예: 우편 재발송 로그 확인 완료)"
                      className="rounded-lg border border-slate-300 px-3 py-2 text-xs text-slate-800"
                    />
                    <button
                      type="submit"
                      disabled={saving}
                      className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                    >
                      {saving ? "저장 중..." : "판정 저장"}
                    </button>
                  </div>

                  {saveMessage && (
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
                      {saveMessage}
                    </div>
                  )}
                </form>

                {activeCase.verdicts.length > 0 && (
                  <div className="mt-4 space-y-2 border-t border-slate-100 pt-3">
                    <div className="text-xs font-semibold text-slate-700">
                      저장된 판정 이력 ({activeCase.verdicts.length}건)
                    </div>
                    {activeCase.verdicts.map((rec) => {
                      const meta = VERDICT_META[rec.verdict];
                      return (
                        <div
                          key={rec.id}
                          className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            <span
                              className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${meta.badgeCls}`}
                            >
                              {meta.symbol} {meta.label}
                            </span>
                            <span className="font-medium text-slate-800">
                              {rec.reviewer_label}
                            </span>
                            {rec.note && (
                              <span className="text-slate-600">{rec.note}</span>
                            )}
                          </div>
                          <span className="font-mono text-[10px] text-slate-400">
                            {rec.created_at_utc} · ({rec.mapped_general_verdict})
                          </span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
            </div>
          )}
        </div>
      )}

      <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
        <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
          <ShieldCheck className="h-4 w-4 text-slate-600" />
          지갑 변경 금지 원칙
        </div>
        <p>
          보상 중복 검토와 판정 저장은 운영 검토 기록만 남기며 실제 게임 서버 지갑 회수나 자동 복구를 수행하지 않습니다.
        </p>
      </footer>
    </main>
  );
}

export default function RewardsReviewPage() {
  return (
    <Suspense
      fallback={
        <main className="mx-auto max-w-6xl px-4 py-12 text-center text-xs text-slate-500">
          보상 중복 검토 화면을 준비 중입니다...
        </main>
      }
    >
      <RewardsInner />
    </Suspense>
  );
}
