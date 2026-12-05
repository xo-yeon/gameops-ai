"use client";

import {
  AlertCircle,
  Bot,
  Coins,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useEffect, useState } from "react";
import { fetchReportBriefing, generateReportBriefing } from "@/lib/api";
import type { BriefingResponse, ObservationSource } from "@/types/gameops";

interface Props {
  reportId: string;
  inputSource: ObservationSource;
  selectedEventIds: string[];
  onSelectEvidence: (candidateId: string, eventIds: string[]) => void;
}

export function AiBriefingPanel({
  reportId,
  inputSource,
  selectedEventIds,
  onSelectEvidence,
}: Props) {
  const [data, setData] = useState<BriefingResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    fetchReportBriefing(reportId)
      .then((res) => {
        if (active) setData(res);
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error ? err.message : "AI 브리핑 상태 조회 실패"
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [reportId]);

  const handleGenerate = async () => {
    setGenerating(true);
    setError(null);
    try {
      const res = await generateReportBriefing(reportId);
      setData(res);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "AI 브리핑 생성에 실패했습니다."
      );
      // Refresh status so budget reflects reserved/actual ledger changes
      fetchReportBriefing(reportId)
        .then((res) => setData(res))
        .catch(() => {});
    } finally {
      setGenerating(false);
    }
  };

  const aiStatus = data?.ai_status;
  const briefing = data?.briefing;
  const metadata = data?.metadata;
  const isSynthetic = inputSource === "synthetic";
  const canClickGenerate =
    !generating &&
    isSynthetic &&
    Boolean(briefing || (aiStatus && aiStatus.ready));

  return (
    <section className="rounded-xl border border-indigo-200 bg-white p-5 shadow-xs">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Bot className="h-4 w-4 text-indigo-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              AI 브리핑 (Claude Sonnet 5.5 · 인용 검증 적용)
            </h3>
            {metadata?.cached && (
              <span className="rounded bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-800">
                캐시 재사용 (추가 비용 0원)
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500">
            결정적 판정·수치를 변경하지 않으며, 모든 인용 <code className="font-mono">candidate_id</code>와{" "}
            <code className="font-mono">event_id</code>가 코드 검증을 통과할 때만 표시됩니다.
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          {aiStatus && (
            <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] text-slate-700">
              <Coins className="h-3.5 w-3.5 text-amber-600" />
              <span>
                UTC {aiStatus.budget.utc_month}:{" "}
                <strong className="font-mono">
                  {aiStatus.budget.month_spent_krw.toLocaleString()}원
                </strong>{" "}
                / {aiStatus.budget.monthly_cap_krw.toLocaleString()}원 (추정)
              </span>
            </div>
          )}

          {!briefing && (
            <button
              type="button"
              disabled={!canClickGenerate}
              onClick={handleGenerate}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
            >
              {generating ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  브리핑 생성 중...
                </>
              ) : (
                <>
                  <Sparkles className="h-3.5 w-3.5" />
                  AI 브리핑 생성
                </>
              )}
            </button>
          )}
        </div>
      </div>

      {loading && (
        <div className="mt-3 text-xs text-slate-500">AI 브리핑 상태 확인 중...</div>
      )}

      {!loading && !briefing && aiStatus && !aiStatus.ready && (
        <div className="mt-3 flex items-start gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
          <Lock className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-400" />
          <div>
            <div className="font-semibold text-slate-700">AI 브리핑 비활성 상태</div>
            <p className="mt-0.5">{aiStatus.reason}</p>
          </div>
        </div>
      )}

      {!loading && !isSynthetic && (
        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          현재 정책상 <code className="font-mono">input_source=&quot;synthetic&quot;</code>인 리포트만 AI 브리핑을 생성할 수 있습니다.
        </div>
      )}

      {error && (
        <div className="mt-3 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {briefing && metadata && (
        <div className="mt-4 space-y-4 border-t border-slate-100 pt-4">
          {/* Summary */}
          <div className="rounded-lg border border-indigo-100 bg-indigo-50/40 p-3.5 text-sm text-slate-800">
            <div className="mb-1 text-xs font-semibold text-indigo-800">
              요약 브리핑
            </div>
            <p>{briefing.summary}</p>
          </div>

          {/* Findings */}
          {briefing.findings.length > 0 && (
            <div className="space-y-3">
              {briefing.findings.map((f) => (
                <div
                  key={f.candidate_id}
                  className="rounded-lg border border-slate-200 bg-slate-50/40 p-3.5 text-xs"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded bg-indigo-100 px-2 py-0.5 font-mono font-semibold text-indigo-800">
                      {f.candidate_id}
                    </span>
                    <span className="text-[11px] font-medium text-emerald-700">
                      ✓ 인용 검증 통과 ({f.evidence_event_ids.length}건)
                    </span>
                  </div>
                  <p className="mt-2 text-slate-800">{f.explanation}</p>

                  <div className="mt-2.5 grid grid-cols-1 gap-2 md:grid-cols-2">
                    <div className="rounded border border-amber-200 bg-amber-50/50 p-2.5">
                      <div className="mb-1 font-semibold text-amber-900">
                        가능한 원인 (가설 · 단정 아님)
                      </div>
                      <ul className="list-disc space-y-0.5 pl-4 text-amber-950">
                        {f.possible_causes.map((c) => (
                          <li key={c}>{c}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded border border-slate-200 bg-white p-2.5">
                      <div className="mb-1 font-semibold text-slate-900">
                        권장 확인 항목
                      </div>
                      <ul className="list-disc space-y-0.5 pl-4 text-slate-700">
                        {f.recommended_checks.map((c) => (
                          <li key={c}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {f.evidence_event_ids.length > 0 && (
                    <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                      <span className="text-[11px] text-slate-500">
                        인용 근거 event_id:
                      </span>
                      {f.evidence_event_ids.map((eid) => (
                        <button
                          key={eid}
                          type="button"
                          onClick={() => onSelectEvidence(f.candidate_id, [eid])}
                          className={`rounded border px-1.5 py-0.5 font-mono text-[11px] transition ${
                            selectedEventIds.includes(eid)
                              ? "border-blue-600 bg-blue-50 font-semibold text-blue-700"
                              : "border-slate-200 bg-white text-slate-700 hover:border-blue-400"
                          }`}
                        >
                          {eid}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}

          {/* Limitations & Cost metadata */}
          <div className="flex flex-col gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-[11px] text-slate-600 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-1.5">
              <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-slate-500" />
              <span>{briefing.limitations.join(" · ")}</span>
            </div>
            <div className="shrink-0 font-mono text-slate-700">
              {metadata.model} · in {metadata.input_tokens} / out{" "}
              {metadata.output_tokens} tok · 약 {metadata.estimated_krw}원 (추정치, 1 USD=
              {metadata.usd_krw_rate}원)
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
