"use client";

import {
  AlertCircle,
  Database,
  Play,
  RefreshCw,
  Unplug,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  ApiError,
  analyzeDataLabWorld,
  fetchDataLabStatus,
  fetchDataLabWorlds,
} from "@/lib/api";
import type { DataLabStatusResponse, DataLabWorld } from "@/types/gameops";

const ERROR_CODE_LABELS: Record<string, string> = {
  timeout: "타임아웃",
  auth_failed: "인증 실패",
  range_exceeded: "범위 초과",
  format_mismatch: "형식 불일치",
  not_configured: "미설정",
  world_not_found: "World 없음",
  upstream_error: "서버 연결 오류",
};

export function DataLabConnectorPanel() {
  const router = useRouter();
  const [status, setStatus] = useState<DataLabStatusResponse | null>(null);
  const [worlds, setWorlds] = useState<DataLabWorld[]>([]);
  const [selectedWorldId, setSelectedWorldId] = useState("");
  const [fromDay, setFromDay] = useState("0");
  const [toDay, setToDay] = useState("13");

  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<{ code?: string; message: string } | null>(
    null
  );

  const selectedWorld = worlds.find((world) => world.world_id === selectedWorldId);
  const hasDays = (selectedWorld?.next_day_index ?? 0) > 0;
  const lastDay = selectedWorld ? selectedWorld.next_day_index - 1 : undefined;

  const applyDefaultWindow = useCallback((world: DataLabWorld) => {
    if (world.next_day_index === 0) {
      setFromDay("");
      setToDay("");
      return;
    }
    const end = world.next_day_index - 1;
    const start = Math.max(0, end - 13);
    setFromDay(String(start));
    setToDay(String(end));
  }, []);

  const loadWorlds = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const st = await fetchDataLabStatus();
      setStatus(st);
      if (!st.configured) {
        setWorlds([]);
        return;
      }
      const res = await fetchDataLabWorlds();
      setWorlds(res.worlds);
      const first = res.worlds.find((world) => world.next_day_index > 0) ?? res.worlds[0];
      setSelectedWorldId(first?.world_id ?? "");
      if (first) applyDefaultWindow(first);
    } catch (err) {
      if (err instanceof ApiError) {
        setError({ code: err.code, message: err.message });
      } else {
        setError({
          message:
            err instanceof Error
              ? err.message
              : "game-data-lab 연결 확인에 실패했습니다.",
        });
      }
    } finally {
      setLoading(false);
    }
  }, [applyDefaultWindow]);

  useEffect(() => {
    loadWorlds();
  }, [loadWorlds]);

  const handleWorldChange = (worldId: string) => {
    setError(null);
    setSelectedWorldId(worldId);
    const found = worlds.find((w) => w.world_id === worldId);
    if (found) applyDefaultWindow(found);
  };

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!hasDays || analyzing || fromDay === "" || toDay === "") return;
    setAnalyzing(true);
    setError(null);
    try {
      const res = await analyzeDataLabWorld({
        world_id: selectedWorldId,
        from_day: Number(fromDay),
        to_day: Number(toDay),
      });
      router.push(`/reports/${encodeURIComponent(res.report.report_id)}`);
    } catch (err) {
      if (err instanceof ApiError) {
        setError({ code: err.code, message: err.message });
      } else {
        setError({
          message:
            err instanceof Error
              ? err.message
              : "game-data-lab 관측 분석에 실패했습니다.",
        });
      }
      setAnalyzing(false);
    }
  };

  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-emerald-600" />
            <h2 className="text-sm font-semibold text-slate-900">
              game-data-lab 읽기 커넥터 (G03)
            </h2>
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                status?.configured
                  ? "bg-emerald-100 text-emerald-800"
                  : "bg-slate-200 text-slate-700"
              }`}
            >
              {status?.configured ? "연결 설정됨" : "미설정"}
            </span>
          </div>
          <p className="mt-0.5 text-xs text-slate-500">
            백엔드 읽기 키(<code className="font-mono">GAMEOPS_DATALAB_READ_KEY</code>)로{" "}
            <code className="font-mono">/observations</code>를 조회해 분석합니다. 기본 기간은 최근 14일(최대 31일)입니다.
          </p>
        </div>

        <button
          type="button"
          onClick={loadWorlds}
          disabled={loading}
          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
          새로고침
        </button>
      </div>

      {!loading && status && !status.configured && (
        <div className="mt-3 flex items-start gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600">
          <Unplug className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
          <div>
            <div className="font-semibold text-slate-700">
              읽기 커넥터 미설정 (로컬 샘플·JSON 업로드는 정상 동작)
            </div>
            <p className="mt-0.5">{status.reason}</p>
          </div>
        </div>
      )}

      {error && (
        <div className="mt-3 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <div>
            {error.code && (
              <span className="mr-1.5 rounded bg-rose-200/80 px-1.5 py-0.5 font-semibold text-rose-900">
                {ERROR_CODE_LABELS[error.code] || error.code}
              </span>
            )}
            <span>{error.message}</span>
          </div>
        </div>
      )}

      {!loading && status?.configured && (
        <form
          onSubmit={handleAnalyze}
          className="mt-4 grid grid-cols-1 gap-3 border-t border-slate-100 pt-4 md:grid-cols-[2fr_1fr_1fr_auto]"
        >
          <label className="space-y-1 text-xs">
            <span className="font-semibold text-slate-600">World 선택</span>
            <select
              value={selectedWorldId}
              disabled={analyzing}
              onChange={(e) => handleWorldChange(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs text-slate-800"
            >
              {worlds.length === 0 ? (
                <option value="">조회 가능한 world 없음</option>
              ) : (
                worlds.map((w) => (
                  <option key={w.world_id} value={w.world_id}>
                    {w.name} ({w.world_id} · {w.next_day_index}일 생성됨)
                  </option>
                ))
              )}
            </select>
          </label>

          <label className="space-y-1 text-xs">
            <span className="font-semibold text-slate-600">시작 일자 (from_day)</span>
            <input
              type="number"
              min={0}
              max={lastDay}
              required
              disabled={!hasDays || analyzing}
              value={fromDay}
              onChange={(e) => setFromDay(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs text-slate-800"
            />
          </label>

          <label className="space-y-1 text-xs">
            <span className="font-semibold text-slate-600">종료 일자 (to_day)</span>
            <input
              type="number"
              min={0}
              max={lastDay}
              required
              disabled={!hasDays || analyzing}
              value={toDay}
              onChange={(e) => setToDay(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-xs text-slate-800"
            />
          </label>

          <div className="flex items-end">
            <button
              type="submit"
              disabled={!hasDays || analyzing || fromDay === "" || toDay === ""}
              className="inline-flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-40 md:w-auto"
            >
              {analyzing ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  조회·분석 중...
                </>
              ) : (
                <>
                  <Play className="h-3.5 w-3.5" />
                  불러와 분석
                </>
              )}
            </button>
          </div>
          {selectedWorld && !hasDays && (
            <p className="text-xs text-slate-600 md:col-span-4">
              이 world에는 아직 생성된 일자가 없습니다.
            </p>
          )}
        </form>
      )}
    </section>
  );
}
