"use client";

import {
  Database,
  FileJson,
  Play,
  RefreshCw,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { DataLabConnectorPanel } from "@/components/DataLabConnectorPanel";
import {
  analyzeObservation,
  fetchFixtureInput,
  fetchFixtures,
  getApiBaseUrl,
} from "@/lib/api";
import type { FixtureSummary } from "@/types/gameops";

export default function DataImportPage() {
  const router = useRouter();
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const [fixtures, setFixtures] = useState<FixtureSummary[]>([]);
  const [loadingInit, setLoadingInit] = useState(true);
  const [runningId, setRunningId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchFixtures()
      .then((fxList) => {
        if (active) setFixtures(fxList);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          `분석 서버(${getApiBaseUrl()})에 연결할 수 없습니다: ${
            err instanceof Error ? err.message : "Unknown error"
          }`
        );
      })
      .finally(() => {
        if (active) setLoadingInit(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const handleAnalyzeFixture = async (fixtureId: string) => {
    setRunningId(fixtureId);
    setError(null);
    try {
      const obs = await fetchFixtureInput(fixtureId);
      const res = await analyzeObservation(obs);
      router.push(`/reports/${encodeURIComponent(res.report.report_id)}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "분석 요청에 실패했습니다.");
      setRunningId(null);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setRunningId("__upload__");
    setError(null);
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      const res = await analyzeObservation(parsed);
      router.push(`/reports/${encodeURIComponent(res.report.report_id)}`);
    } catch (err) {
      setError(
        `업로드 JSON 검증 실패: ${
          err instanceof Error ? err.message : "유효한 JSON 형식이 아닙니다."
        }`
      );
      setRunningId(null);
    } finally {
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 pb-14 sm:px-6">
      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-blue-600" />
              <h1 className="text-base font-bold text-slate-900">
                데이터 가져오기
              </h1>
            </div>
            <p className="text-xs text-slate-600">
              표준 합성 샘플을 실행하거나, 관측 JSON 파일 업로드 또는{" "}
              <code className="font-mono">game-data-lab</code>에서 데이터를 불러와 리포트를 생성합니다.
            </p>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept="application/json,.json"
              onChange={handleFileUpload}
              className="hidden"
            />
            <button
              type="button"
              disabled={runningId !== null}
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-xs font-semibold text-white shadow-xs hover:bg-blue-700 disabled:opacity-50"
            >
              {runningId === "__upload__" ? (
                <RefreshCw className="h-4 w-4 animate-spin" />
              ) : (
                <Upload className="h-4 w-4" />
              )}
              JSON 파일 업로드 분석
            </button>
          </div>
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-xs text-rose-800"
          >
            {error}
          </div>
        )}
      </section>

      <DataLabConnectorPanel />

      <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs sm:p-6">
        <div className="mb-4">
          <h2 className="text-sm font-semibold text-slate-900">
            표준 합성 샘플 (원클릭 분석)
          </h2>
          <p className="text-xs text-slate-500">
            정상 기준선, 접속 감소·공급 집중, 보상 중복·잔액 불일치, 자료 부족 시나리오를 바로 분석합니다.
          </p>
        </div>

        {loadingInit ? (
          <div className="flex items-center gap-2 py-8 text-xs text-slate-500">
            <RefreshCw className="h-4 w-4 animate-spin" />
            샘플 목록을 불러오는 중입니다...
          </div>
        ) : fixtures.length === 0 ? (
          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
            사용 가능한 샘플이 없습니다.
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {fixtures.map((fx) => {
              const isRunning = runningId === fx.fixture_id;
              return (
                <div
                  key={fx.fixture_id}
                  className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4 transition hover:border-blue-300 hover:bg-white"
                >
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-slate-900">
                        <FileJson className="h-3.5 w-3.5 text-blue-600" />
                        {fx.fixture_id}
                      </span>
                      <span className="rounded bg-slate-200/80 px-1.5 py-0.5 text-[10px] font-medium text-slate-700">
                        {fx.source === "synthetic" ? "합성 데이터" : fx.source}
                      </span>
                    </div>
                    <p className="text-xs font-medium text-slate-700">
                      {fx.dataset_label}
                    </p>
                    <div className="flex flex-wrap gap-2 text-[11px] text-slate-500">
                      <span>기록 {fx.event_count.toLocaleString()}건</span>
                      <span>·</span>
                      <span>완료 {fx.completed_utc_days}일</span>
                      {fx.has_partial_day && (
                        <span className="rounded bg-amber-100 px-1.5 text-[10px] font-medium text-amber-800">
                          부분 일자 포함
                        </span>
                      )}
                    </div>
                  </div>

                  <button
                    type="button"
                    disabled={runningId !== null}
                    onClick={() => handleAnalyzeFixture(fx.fixture_id)}
                    className="mt-4 inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:border-blue-600 hover:bg-blue-600 hover:text-white disabled:opacity-50"
                  >
                    {isRunning ? (
                      <>
                        <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                        분석 중...
                      </>
                    ) : (
                      <>
                        <Play className="h-3.5 w-3.5" />
                        분석 실행 및 리포트 열기
                      </>
                    )}
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <footer className="rounded-xl border border-slate-200 bg-slate-100/80 p-4 text-xs text-slate-600">
        <div className="mb-1 flex items-center gap-1.5 font-semibold text-slate-800">
          <ShieldCheck className="h-4 w-4 text-slate-600" />
          데이터 경계 안내
        </div>
        <p>
          관측 데이터 재생은 실제 게임 지갑·원장 상태를 변경하지 않습니다. 개인정보·비밀키·평가 정답 필드가 포함된 입력은 자동으로 거부됩니다.
        </p>
      </footer>
    </main>
  );
}
