"use client";

import {
  AlertCircle,
  Check,
  FileSearch,
  Info,
  MessageSquarePlus,
  ShieldAlert,
} from "lucide-react";
import { useState } from "react";
import type {
  AnomalyCandidate,
  TriageRecord,
  TriageVerdict,
} from "@/types/gameops";

const SEVERITY_STYLE = {
  high: "bg-rose-50 text-rose-700 border-rose-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  info: "bg-slate-100 text-slate-700 border-slate-300",
} as const;

const VERDICT_LABELS: Record<TriageVerdict, string> = {
  needs_investigation: "조사 필요",
  false_positive: "정상 (오탐)",
  intended_patch: "패치·이벤트 의도됨",
  ingestion_bug: "수집·파이프라인 오류",
};

interface Props {
  candidates: AnomalyCandidate[];
  triageRecords: TriageRecord[];
  selectedEventIds: string[];
  onSelectEvidence: (candidateId: string, eventIds: string[]) => void;
  onSubmitTriage: (
    candidateId: string,
    verdict: TriageVerdict,
    reviewer: string,
    note: string
  ) => Promise<void>;
}

export function AnomalyCandidatesPanel({
  candidates,
  triageRecords,
  selectedEventIds,
  onSelectEvidence,
  onSubmitTriage,
}: Props) {
  const [openTriageFor, setOpenTriageFor] = useState<string | null>(null);
  const [verdict, setVerdict] = useState<TriageVerdict>("needs_investigation");
  const [reviewer, setReviewer] = useState("liveops-operator");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async (candidateId: string) => {
    setSaving(true);
    try {
      await onSubmitTriage(candidateId, verdict, reviewer.trim() || "operator", note.trim());
      setNote("");
      setOpenTriageFor(null);
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            이상 후보 &amp; 근거 보고 ({candidates.length}건)
          </h3>
          <p className="text-xs text-slate-500">
            모든 후보는 원시 <code className="font-mono">event_id</code>와 불확실성을 함께 제시합니다. 근거 ID를 클릭하면 하단 인스펙터에서 원시 이벤트를 확인합니다.
          </p>
        </div>
      </div>

      {candidates.length === 0 ? (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-4 text-sm text-emerald-800">
          기준 완료 일자 대비 검출된 이상 후보가 없습니다. (정상 대조 상태)
        </div>
      ) : (
        <div className="space-y-4">
          {candidates.map((cand) => {
            const candTriage = triageRecords.filter(
              (t) => t.candidate_id === cand.candidate_id
            );
            const isEvidenceActive =
              cand.evidence_event_ids.length > 0 &&
              cand.evidence_event_ids.every((id) => selectedEventIds.includes(id));

            return (
              <article
                key={cand.candidate_id}
                className="rounded-xl border border-slate-200 bg-slate-50/40 p-4"
              >
                <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-slate-500">
                        {cand.candidate_id}
                      </span>
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold uppercase ${
                          SEVERITY_STYLE[cand.severity]
                        }`}
                      >
                        {cand.severity}
                      </span>
                      <span className="rounded bg-slate-200/80 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                        {cand.category}
                      </span>
                    </div>
                    <h4 className="text-sm font-semibold text-slate-900">
                      {cand.title}
                    </h4>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        onSelectEvidence(cand.candidate_id, cand.evidence_event_ids)
                      }
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition ${
                        isEvidenceActive
                          ? "border-blue-600 bg-blue-600 text-white"
                          : "border-slate-300 bg-white text-slate-700 hover:bg-slate-100"
                      }`}
                    >
                      <FileSearch className="h-3.5 w-3.5" />
                      근거 이벤트 ({cand.evidence_event_ids.length})
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setOpenTriageFor(
                          openTriageFor === cand.candidate_id ? null : cand.candidate_id
                        )
                      }
                      className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      <MessageSquarePlus className="h-3.5 w-3.5" />
                      검토 기록
                    </button>
                  </div>
                </div>

                <p className="mt-2 text-sm text-slate-700">{cand.summary}</p>

                <div className="mt-3 grid grid-cols-1 gap-2 text-xs sm:grid-cols-2">
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <span className="text-slate-500">기준값 (Baseline): </span>
                    <span className="font-mono font-semibold text-slate-900">
                      {String(cand.baseline_value ?? "-")}
                    </span>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <span className="text-slate-500">최근 관측값 (Recent): </span>
                    <span className="font-mono font-semibold text-slate-900">
                      {String(cand.recent_value ?? "-")}
                    </span>
                  </div>
                </div>

                {cand.temporal_context.length > 0 && (
                  <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
                    <span className="inline-flex items-center gap-1 font-medium text-indigo-700">
                      <Info className="h-3.5 w-3.5" />
                      동시 발생 맥락(참고):
                    </span>
                    {cand.temporal_context.map((ctx) => (
                      <span
                        key={ctx}
                        className="rounded bg-indigo-50 px-2 py-0.5 text-indigo-800"
                      >
                        {ctx}
                      </span>
                    ))}
                  </div>
                )}

                {/* Uncertainty & Recommended Checks */}
                <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                  <div className="rounded-lg border border-amber-200/80 bg-amber-50/60 p-3 text-xs text-amber-950">
                    <div className="mb-1 flex items-center gap-1 font-semibold">
                      <ShieldAlert className="h-3.5 w-3.5" />
                      불확실성 · 단정 금지 경계
                    </div>
                    <p>{cand.uncertainty}</p>
                  </div>

                  <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-700">
                    <div className="mb-1 flex items-center gap-1 font-semibold text-slate-900">
                      <AlertCircle className="h-3.5 w-3.5" />
                      권장 확인 절차
                    </div>
                    <ul className="list-disc space-y-1 pl-4">
                      {cand.recommended_checks.map((chk) => (
                        <li key={chk}>{chk}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Evidence Event ID chips */}
                <div className="mt-3 flex flex-wrap items-center gap-1.5">
                  <span className="text-[11px] font-medium text-slate-500">
                    근거 event_id:
                  </span>
                  {cand.evidence_event_ids.slice(0, 12).map((eid) => (
                    <button
                      key={eid}
                      type="button"
                      onClick={() => onSelectEvidence(cand.candidate_id, [eid])}
                      className={`rounded border px-1.5 py-0.5 font-mono text-[11px] transition ${
                        selectedEventIds.includes(eid)
                          ? "border-blue-600 bg-blue-50 font-semibold text-blue-700"
                          : "border-slate-200 bg-white text-slate-700 hover:border-blue-400"
                      }`}
                    >
                      {eid}
                    </button>
                  ))}
                  {cand.evidence_event_ids.length > 12 && (
                    <span className="text-[11px] text-slate-500">
                      외 {cand.evidence_event_ids.length - 12}건
                    </span>
                  )}
                </div>

                {/* Inline Triage Form */}
                {openTriageFor === cand.candidate_id && (
                  <div className="mt-3 rounded-lg border border-blue-200 bg-blue-50/50 p-3 text-xs">
                    <div className="mb-2 font-semibold text-slate-900">
                      운영자 검토 판정 저장 (DB 영구 기록)
                    </div>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                      <select
                        value={verdict}
                        onChange={(e) => setVerdict(e.target.value as TriageVerdict)}
                        className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-slate-800"
                      >
                        {Object.entries(VERDICT_LABELS).map(([k, v]) => (
                          <option key={k} value={k}>
                            {v}
                          </option>
                        ))}
                      </select>
                      <input
                        type="text"
                        value={reviewer}
                        onChange={(e) => setReviewer(e.target.value)}
                        placeholder="검토자 이름/역할"
                        className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-slate-800"
                      />
                      <input
                        type="text"
                        value={note}
                        onChange={(e) => setNote(e.target.value)}
                        placeholder="검토 메모 (예: 패치노트 확인 필요)"
                        className="rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-slate-800"
                      />
                    </div>
                    <div className="mt-2 flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => setOpenTriageFor(null)}
                        className="rounded-md border border-slate-300 bg-white px-3 py-1 text-slate-600 hover:bg-slate-50"
                      >
                        취소
                      </button>
                      <button
                        type="button"
                        disabled={saving}
                        onClick={() => handleSave(cand.candidate_id)}
                        className="inline-flex items-center gap-1 rounded-md bg-blue-600 px-3 py-1 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                      >
                        <Check className="h-3.5 w-3.5" />
                        {saving ? "저장 중..." : "판정 저장"}
                      </button>
                    </div>
                  </div>
                )}

                {/* Persisted Triage History for this Candidate */}
                {candTriage.length > 0 && (
                  <div className="mt-3 space-y-1.5 border-t border-slate-200 pt-2.5 text-xs">
                    <div className="font-medium text-slate-600">
                      저장된 검토 이력 ({candTriage.length})
                    </div>
                    {candTriage.map((t) => (
                      <div
                        key={t.id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-slate-200 bg-white px-2.5 py-1.5"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="rounded bg-slate-900 px-1.5 py-0.5 text-[11px] font-medium text-white">
                            {VERDICT_LABELS[t.verdict]}
                          </span>
                          <span className="font-medium text-slate-800">
                            {t.reviewer_label}
                          </span>
                          {t.note && (
                            <span className="text-slate-600">— {t.note}</span>
                          )}
                        </div>
                        <span className="font-mono text-[10px] text-slate-400">
                          {t.created_at_utc}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
