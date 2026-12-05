"use client";

import { AlertTriangle, ArrowUpRight, Flag } from "lucide-react";
import { useRouter } from "next/navigation";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CATEGORY_LABELS, SEVERITY_META } from "@/lib/labels";
import type { AnomalyCandidate, DailyMetric } from "@/types/gameops";

interface DailyMetricsChartsProps {
  dailyMetrics: DailyMetric[];
  anomalyCandidates?: AnomalyCandidate[];
  reportId?: string;
}

export function DailyMetricsCharts({
  dailyMetrics,
  anomalyCandidates = [],
  reportId,
}: DailyMetricsChartsProps) {
  const router = useRouter();

  if (dailyMetrics.length === 0) {
    return (
      <section className="rounded-xl border border-slate-200 bg-white p-8 text-center text-xs text-slate-500">
        표시할 일별 관측 지표가 없습니다.
      </section>
    );
  }

  const completed = dailyMetrics.filter((d) => !d.is_partial);
  const partialDay = dailyMetrics.find((d) => d.is_partial);
  const periodLabel = `${dailyMetrics[0].utc_date} ~ ${
    dailyMetrics[dailyMetrics.length - 1].utc_date
  } (UTC)`;

  // Determine anomaly window dates (recent completed window when activity/economy anomalies exist)
  const hasWindowAnomaly = anomalyCandidates.some((c) =>
    [
      "activity_drop",
      "currency_supply_surge",
      "supply_concentration",
      "sink_ratio_drop",
    ].includes(c.category)
  );
  const win = Math.min(3, Math.floor(completed.length / 2));
  const anomalyStartDate =
    hasWindowAnomaly && win > 0
      ? completed[completed.length - win]?.utc_date
      : null;

  const firstAnomalyId = anomalyCandidates[0]?.candidate_id;

  const data = dailyMetrics.map((m) => ({
    label: m.is_partial ? `${m.utc_date} (부분)` : m.utc_date,
    rawDate: m.utc_date,
    isPartial: m.is_partial,
    dau: m.dau,
    sessions: m.session_count,
    supply: m.currency_supply,
    sink: m.currency_sink,
    top1Pct: Number((m.top1_user_supply_share * 100).toFixed(1)),
    top1User: m.top1_user_id || "-",
    annotations: m.annotations,
  }));

  const annotationMarkers = data.flatMap((row) =>
    row.annotations.map((ann) => ({
      id: ann.annotation_id,
      x: row.label,
      type: ann.type,
      label: ann.label,
      version: ann.game_version,
    }))
  );

  const navigateToEvidence = (candidateId?: string) => {
    if (!reportId) return;
    const qs = candidateId
      ? `?candidate=${encodeURIComponent(candidateId)}`
      : "";
    router.push(`/reports/${encodeURIComponent(reportId)}/anomalies${qs}`);
  };

  // Severity & Category distribution data
  const severityCounts = (["high", "medium", "info"] as const).map((sev) => ({
    severity: sev,
    label: `${SEVERITY_META[sev].symbol} ${SEVERITY_META[sev].label}`,
    count: anomalyCandidates.filter((c) => c.severity === sev).length,
  }));

  const categoryCounts = Object.entries(
    anomalyCandidates.reduce<Record<string, { count: number; firstId: string }>>(
      (acc, c) => {
        if (!acc[c.category]) {
          acc[c.category] = { count: 0, firstId: c.candidate_id };
        }
        acc[c.category].count += 1;
        return acc;
      },
      {}
    )
  ).map(([cat, info]) => ({
    category: cat,
    label: CATEGORY_LABELS[cat as AnomalyCandidate["category"]] ?? cat,
    count: info.count,
    firstId: info.firstId,
  }));

  return (
    <div className="space-y-4">
      {/* Period & Annotation Context Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs shadow-xs">
        <div className="flex flex-wrap items-center gap-2 text-slate-600">
          <span className="font-semibold text-slate-800">관측 기간:</span>
          <span className="font-mono">{periodLabel}</span>
          <span>· 완료 {completed.length}일</span>
          {partialDay && (
            <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-900">
              ※ 부분 일자({partialDay.utc_date})는 기준 비교에서 제외
            </span>
          )}
        </div>
        {reportId && anomalyCandidates.length > 0 && (
          <button
            type="button"
            onClick={() => navigateToEvidence(firstAnomalyId)}
            className="inline-flex items-center gap-1 font-semibold text-blue-600 hover:text-blue-700"
          >
            차트 클릭 또는 여기서 근거 보기
            <ArrowUpRight className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      {/* Primary Row: DAU Line + Supply/Sink Bar */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {/* 1. DAU Line Chart */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                일별 접속 유저(DAU) 및 세션 추이
              </h3>
              <p className="text-xs text-slate-500">
                단위: 명 / 회 (UTC 하루 고유 접속자 · 리텐션 지표가 아님)
              </p>
            </div>
            {anomalyStartDate && (
              <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-800">
                <AlertTriangle className="h-3 w-3" />
                이상 구간 시작: {anomalyStartDate}
              </span>
            )}
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={data}
                margin={{ top: 16, right: 16, left: 0, bottom: 4 }}
                onClick={() => {
                  if (reportId && firstAnomalyId) {
                    navigateToEvidence(firstAnomalyId);
                  }
                }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis
                  allowDecimals={false}
                  tick={{ fontSize: 11, fill: "#475569" }}
                />
                <Tooltip
                  contentStyle={{
                    fontSize: "12px",
                    borderRadius: "8px",
                    borderColor: "#cbd5e1",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                {anomalyStartDate && (
                  <ReferenceLine
                    x={anomalyStartDate}
                    stroke="#e11d48"
                    strokeDasharray="4 4"
                    label={{
                      value: "▲ 이상 구간",
                      position: "top",
                      fill: "#be123c",
                      fontSize: 10,
                    }}
                  />
                )}
                {annotationMarkers.map((m) => (
                  <ReferenceLine
                    key={m.id}
                    x={m.x}
                    stroke="#4f46e5"
                    strokeDasharray="2 2"
                    label={{
                      value: `[${m.type === "patch" ? "패치" : m.type === "event" ? "이벤트" : "점검"}] ${m.version || m.label.slice(0, 8)}`,
                      position: "insideTopRight",
                      fill: "#4338ca",
                      fontSize: 10,
                    }}
                  />
                ))}
                <Line
                  type="monotone"
                  dataKey="dau"
                  name="일일 활동 유저(DAU, 명)"
                  stroke="#2563eb"
                  strokeWidth={2.5}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                />
                <Line
                  type="monotone"
                  dataKey="sessions"
                  name="세션 수 (회, 점선)"
                  stroke="#64748b"
                  strokeWidth={2}
                  strokeDasharray="5 4"
                  dot={{ r: 3 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>

          {annotationMarkers.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-100 pt-2.5 text-[11px]">
              {annotationMarkers.map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => navigateToEvidence(firstAnomalyId)}
                  className="inline-flex items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50 px-2 py-0.5 text-indigo-800 hover:bg-indigo-100"
                >
                  <Flag className="h-3 w-3" />
                  <span>
                    {m.x} · {m.label}
                    {m.version ? ` (${m.version})` : ""}
                  </span>
                </button>
              ))}
            </div>
          )}
        </section>

        {/* 2. Currency Supply & Sink Bar Chart */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              일별 재화 공급 · 소비량
            </h3>
            <p className="text-xs text-slate-500">
              단위: 재화량 (전송 재시도 중복 제외 · 공급 증가 ≠ 인플레이션 단정)
            </p>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data}
                margin={{ top: 16, right: 16, left: 0, bottom: 4 }}
                onClick={() => {
                  if (reportId && firstAnomalyId) {
                    navigateToEvidence(firstAnomalyId);
                  }
                }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip
                  contentStyle={{
                    fontSize: "12px",
                    borderRadius: "8px",
                    borderColor: "#cbd5e1",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                {anomalyStartDate && (
                  <ReferenceLine
                    x={anomalyStartDate}
                    stroke="#e11d48"
                    strokeDasharray="4 4"
                  />
                )}
                <Bar
                  dataKey="supply"
                  name="재화 공급 (+)"
                  fill="#059669"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="sink"
                  name="재화 소비 (-)"
                  fill="#d97706"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      </div>

      {/* Secondary Row: Top-1 Concentration + Anomaly Type/Severity Distribution */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {/* 3. Top-1 User Supply Share */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-3">
            <h3 className="text-sm font-bold text-slate-900">
              상위 1명 유저 재화 공급 비중 추이
            </h3>
            <p className="text-xs text-slate-500">
              단위: % (전체 일별 공급 중 최다 수령 1인의 비율 · 점선 60% 주의 기준)
            </p>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart
                data={data}
                margin={{ top: 12, right: 16, left: 0, bottom: 4 }}
                onClick={() => {
                  const conc = anomalyCandidates.find(
                    (c) => c.category === "supply_concentration"
                  );
                  if (reportId) navigateToEvidence(conc?.candidate_id || firstAnomalyId);
                }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#475569" }} />
                <YAxis
                  domain={[0, 100]}
                  unit="%"
                  tick={{ fontSize: 11, fill: "#475569" }}
                />
                <Tooltip
                  formatter={(value) => [`${value}%`, "상위 1명 비중"]}
                  contentStyle={{
                    fontSize: "12px",
                    borderRadius: "8px",
                    borderColor: "#cbd5e1",
                  }}
                />
                <ReferenceLine
                  y={60}
                  stroke="#dc2626"
                  strokeDasharray="4 4"
                  label={{
                    value: "주의 기준 60%",
                    position: "insideTopRight",
                    fill: "#b91c1c",
                    fontSize: 10,
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="top1Pct"
                  name="상위 1명 공급 비중 (%)"
                  stroke="#7c3aed"
                  strokeWidth={2.5}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </section>

        {/* 4. Anomaly Type & Severity Distribution */}
        <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-bold text-slate-900">
                이상 유형 · 심각도 분포
              </h3>
              <p className="text-xs text-slate-500">
                단위: 건 (항목을 누르면 해당 근거 및 검토 화면으로 이동합니다)
              </p>
            </div>
            <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold text-slate-700">
              총 {anomalyCandidates.length}건
            </span>
          </div>

          {anomalyCandidates.length === 0 ? (
            <div className="flex h-48 items-center justify-center rounded-lg border border-emerald-200 bg-emerald-50/60 p-4 text-xs text-emerald-800">
              ✓ 검출된 이상 후보가 없습니다. (정상 범위)
            </div>
          ) : (
            <div className="space-y-4">
              {/* Severity pills */}
              <div className="grid grid-cols-3 gap-2">
                {severityCounts.map((s) => (
                  <div
                    key={s.severity}
                    className={`rounded-lg border p-2.5 text-center ${
                      SEVERITY_META[s.severity].badgeClass
                    }`}
                  >
                    <div className="text-[11px] font-semibold">{s.label}</div>
                    <div className="mt-0.5 font-mono text-lg font-bold">
                      {s.count}건
                    </div>
                  </div>
                ))}
              </div>

              {/* Category horizontal bars */}
              <div className="space-y-2">
                {categoryCounts.map((item) => {
                  const pct = Math.max(
                    12,
                    Math.round((item.count / anomalyCandidates.length) * 100)
                  );
                  return (
                    <button
                      key={item.category}
                      type="button"
                      onClick={() => navigateToEvidence(item.firstId)}
                      className="block w-full rounded-lg border border-slate-200 bg-slate-50/50 p-2 text-left text-xs transition hover:border-blue-400 hover:bg-blue-50/40"
                    >
                      <div className="mb-1 flex items-center justify-between">
                        <span className="font-semibold text-slate-800">
                          {item.label}
                        </span>
                        <span className="font-mono font-semibold text-slate-700">
                          {item.count}건
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                        <div
                          className="h-full rounded-full bg-blue-600"
                          style={{ width: `${pct}%` }}
                        />
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
