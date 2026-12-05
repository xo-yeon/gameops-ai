"use client";

import { Minus, TrendingDown, TrendingUp } from "lucide-react";
import { Area, AreaChart, ResponsiveContainer } from "recharts";

interface KpiSparklineCardProps {
  label: string;
  unit: string;
  value: string;
  deltaText: string | null;
  trend: "up" | "down" | "flat" | null;
  subtitle: string;
  sparkData: { label: string; value: number }[];
  strokeColor?: string;
}

export function KpiSparklineCard({
  label,
  unit,
  value,
  deltaText,
  trend,
  subtitle,
  sparkData,
  strokeColor = "#2563eb",
}: KpiSparklineCardProps) {
  return (
    <div className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="flex items-center justify-between gap-2 text-xs text-slate-600">
        <span className="font-medium">{label}</span>
        <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-600">
          단위: {unit}
        </span>
      </div>

      <div className="mt-2 flex items-end justify-between gap-2">
        <div>
          <div className="font-mono text-2xl font-bold text-slate-900">
            {value}
          </div>
          {deltaText && (
            <div
              className={`mt-1 inline-flex items-center gap-1 text-[11px] font-semibold ${
                trend === "up"
                  ? "text-emerald-700"
                  : trend === "down"
                  ? "text-rose-700"
                  : "text-slate-600"
              }`}
            >
              {trend === "up" && <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />}
              {trend === "down" && <TrendingDown className="h-3.5 w-3.5" aria-hidden="true" />}
              {trend === "flat" && <Minus className="h-3.5 w-3.5" aria-hidden="true" />}
              <span>이전 대비 {deltaText}</span>
            </div>
          )}
        </div>

        {sparkData.length >= 2 && (
          <div className="h-11 w-24 shrink-0" aria-label={`${label} 미니 추이`}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={sparkData}
                margin={{ top: 2, right: 2, left: 2, bottom: 2 }}
              >
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke={strokeColor}
                  strokeWidth={2}
                  fill={strokeColor}
                  fillOpacity={0.12}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="mt-2 border-t border-slate-100 pt-1.5 text-[11px] text-slate-500">
        {subtitle}
      </div>
    </div>
  );
}
