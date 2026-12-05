"use client";

import { BookOpen, ChevronDown, ChevronUp, Table2 } from "lucide-react";
import { useState } from "react";
import type { DailyMetric } from "@/types/gameops";

export function DailyMetricsTable({
  dailyMetrics,
  metricDefinitions,
  defaultExpanded = false,
}: {
  dailyMetrics: DailyMetric[];
  metricDefinitions: Record<string, string>;
  defaultExpanded?: boolean;
}) {
  const [showTable, setShowTable] = useState(defaultExpanded);
  const [showDefs, setShowDefs] = useState(false);

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-bold text-slate-900">
            일별 UTC 수치 표 및 지표 정의
          </h3>
          <p className="text-xs text-slate-500">
            차트 확인 후 세부 수치·게임 버전·패치 주석·지표 계산식을 펼쳐 대조할 수 있습니다.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowDefs((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
          >
            <BookOpen className="h-3.5 w-3.5" />
            지표 정의 {showDefs ? "접기" : "보기"}
            {showDefs ? (
              <ChevronUp className="h-3.5 w-3.5" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" />
            )}
          </button>
          <button
            type="button"
            onClick={() => setShowTable((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50"
          >
            <Table2 className="h-3.5 w-3.5" />
            상세 수치 표 {showTable ? "접기" : `펼치기 (${dailyMetrics.length}일)`}
            {showTable ? (
              <ChevronUp className="h-3.5 w-3.5" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" />
            )}
          </button>
        </div>
      </div>

      {showDefs && (
        <div className="mt-4 grid grid-cols-1 gap-2 rounded-lg border border-indigo-100 bg-indigo-50/50 p-3.5 text-xs text-slate-700 md:grid-cols-2">
          {Object.entries(metricDefinitions).map(([key, desc]) => (
            <div key={key} className="space-y-0.5">
              <div className="font-mono font-semibold text-indigo-900">{key}</div>
              <div className="text-slate-600">{desc}</div>
            </div>
          ))}
        </div>
      )}

      {showTable && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[760px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-slate-600">
                <th className="px-3 py-2 font-semibold">날짜 (UTC)</th>
                <th className="px-3 py-2 text-right font-semibold">접속 유저 (명)</th>
                <th className="px-3 py-2 text-right font-semibold">세션 (회)</th>
                <th className="px-3 py-2 text-right font-semibold">재화 공급</th>
                <th className="px-3 py-2 text-right font-semibold">재화 소비</th>
                <th className="px-3 py-2 text-right font-semibold">순증감</th>
                <th className="px-3 py-2 text-right font-semibold">1인당 공급</th>
                <th className="px-3 py-2 text-right font-semibold">상위 1명 비중</th>
                <th className="px-3 py-2 font-semibold">버전 / 운영 주석</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {dailyMetrics.map((m) => (
                <tr
                  key={m.day_index}
                  className={m.is_partial ? "bg-amber-50/40" : "hover:bg-slate-50/70"}
                >
                  <td className="px-3 py-2 font-mono text-slate-800">
                    <span>{m.utc_date}</span>
                    {m.is_partial && (
                      <span className="ml-1.5 rounded bg-amber-100 px-1.5 py-0.5 font-sans text-[10px] font-semibold text-amber-800">
                        부분 일자
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-right font-semibold text-slate-900">
                    {m.dau.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right text-slate-600">
                    {m.session_count.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-emerald-700">
                    +{m.currency_supply.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-amber-700">
                    -{m.currency_sink.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-slate-800">
                    {m.net_currency_delta >= 0 ? "+" : ""}
                    {m.net_currency_delta.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right font-mono text-slate-700">
                    {m.supply_per_active_user.toLocaleString()}
                  </td>
                  <td className="px-3 py-2 text-right font-mono">
                    <span
                      className={
                        m.top1_user_supply_share >= 0.6
                          ? "rounded bg-rose-100 px-1.5 py-0.5 font-semibold text-rose-800"
                          : "text-slate-700"
                      }
                    >
                      {(m.top1_user_supply_share * 100).toFixed(1)}%
                    </span>
                    {m.top1_user_id && (
                      <span className="ml-1 text-[10px] text-slate-400">
                        ({m.top1_user_id})
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2">
                    <div className="flex flex-wrap items-center gap-1">
                      {m.game_versions.map((v) => (
                        <span
                          key={v}
                          className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-700"
                        >
                          v{v}
                        </span>
                      ))}
                      {m.annotations.map((a) => (
                        <span
                          key={a.annotation_id}
                          className="rounded bg-indigo-100 px-1.5 py-0.5 text-[10px] font-medium text-indigo-800"
                        >
                          [{a.type === "patch" ? "패치" : a.type === "event" ? "이벤트" : "점검"}]{" "}
                          {a.label}
                        </span>
                      ))}
                    </div>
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
