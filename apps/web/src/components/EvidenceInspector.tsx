"use client";

import { Filter, X } from "lucide-react";
import type { ObservationEvent } from "@/types/gameops";

export function EvidenceInspector({
  events,
  selectedEventIds,
  activeCandidateId,
  onClearFilter,
}: {
  events: ObservationEvent[] | null;
  selectedEventIds: string[];
  activeCandidateId: string | null;
  onClearFilter: () => void;
}) {
  const hasStoredEvents = events !== null;
  const list = events || [];
  const filtered =
    selectedEventIds.length > 0
      ? list.filter((e) => selectedEventIds.includes(e.event_id))
      : list.slice(0, 50);

  return (
    <section
      id="evidence-inspector"
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
    >
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            인용 원시 이벤트 인스펙터 (Cited Evidence Inspector)
          </h3>
          <p className="text-xs text-slate-500">
            {!hasStoredEvents
              ? "저장된 근거 원본 없음"
              : selectedEventIds.length > 0
              ? `${activeCandidateId ? `[${activeCandidateId}] ` : ""}선택된 근거 이벤트 ${filtered.length}건을 표시 중입니다.`
              : `DB에 저장된 인용 근거 이벤트 ${list.length}건 중 최초 ${Math.min(50, list.length)}건을 표시합니다.`}
          </p>
        </div>

        {selectedEventIds.length > 0 && (
          <button
            type="button"
            onClick={onClearFilter}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <X className="h-3.5 w-3.5" />
            필터 해제
          </button>
        )}
      </div>

      {!hasStoredEvents ? (
        <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-900">
          <Filter className="h-4 w-4 shrink-0 text-amber-600" />
          저장된 근거 원본 없음 — 이전 버전에서 생성된 리포트이거나 원시 근거 이벤트가 함께 저장되지 않았습니다. 동일 입력을 다시 분석하면 근거 원본이 함께 저장됩니다.
        </div>
      ) : list.length === 0 ? (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
          인용된 이상·품질 근거 이벤트가 없습니다. (정상 대조 리포트)
        </div>
      ) : filtered.length === 0 ? (
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
          선택한 event_id({selectedEventIds.join(", ")})와 일치하는 저장 이벤트가 없습니다.
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[740px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                <th className="px-3 py-2 font-semibold">event_id</th>
                <th className="px-3 py-2 font-semibold">event_type</th>
                <th className="px-3 py-2 font-semibold text-right">virtual_tick</th>
                <th className="px-3 py-2 font-semibold">user_id</th>
                <th className="px-3 py-2 font-semibold">version</th>
                <th className="px-3 py-2 font-semibold">payload 상세</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-mono">
              {filtered.map((ev) => (
                <tr
                  key={ev.event_id}
                  className={
                    selectedEventIds.includes(ev.event_id)
                      ? "bg-blue-50/70"
                      : "hover:bg-slate-50"
                  }
                >
                  <td className="px-3 py-2 font-semibold text-slate-900">
                    {ev.event_id}
                  </td>
                  <td className="px-3 py-2 text-slate-700">{ev.event_type}</td>
                  <td className="px-3 py-2 text-right text-slate-600">
                    {ev.virtual_tick.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-slate-800">{ev.user_id}</td>
                  <td className="px-3 py-2 text-slate-600">{ev.game_version}</td>
                  <td className="px-3 py-2 text-[11px] text-slate-700">
                    {ev.event_type === "session_started"
                      ? `session_id=${ev.payload.session_id}`
                      : `tx=${ev.payload.transaction_id} · ${ev.payload.currency} ${
                          ev.payload.delta >= 0 ? "+" : ""
                        }${ev.payload.delta} → bal=${ev.payload.balance_after} (${
                          ev.payload.source
                        })`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
