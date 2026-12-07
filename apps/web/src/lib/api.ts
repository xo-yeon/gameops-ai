import type {
  AiStatusResponse,
  AiUsageResponse,
  AnalyzeResponse,
  BriefingResponse,
  DataLabStatusResponse,
  DataLabWorldsResponse,
  FixtureSummary,
  HealthResponse,
  ObservationInput,
  OpsDraftContent,
  OpsPolicy,
  OpsRunCreateRequest,
  OpsRunDetailResponse,
  OpsRunSummaryItem,
  OpsSimulateResponse,
  ProposalContextResponse,
  ProposalDecisionRecord,
  ProposalDecisionType,
  ReportComparisonResponse,
  ReportSummaryItem,
  RewardCasesResponse,
  RewardVerdict,
  RewardVerdictRecord,
  TrendSnapshotResponse,
  TrendSourcesResponse,
  TriageRecord,
  TriageVerdict,
} from "@/types/gameops";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://127.0.0.1:8000";

export class ApiError extends Error {
  status: number;
  code?: string;
  constructor(status: number, message: string, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    let code: string | undefined;
    try {
      const errBody = await res.json();
      if (typeof errBody.detail === "string") {
        detail = errBody.detail;
      } else if (
        errBody.detail &&
        typeof errBody.detail === "object" &&
        !Array.isArray(errBody.detail) &&
        typeof errBody.detail.message === "string"
      ) {
        detail = errBody.detail.message;
        if (typeof errBody.detail.code === "string") {
          code = errBody.detail.code;
        }
      } else if (Array.isArray(errBody.detail)) {
        detail = errBody.detail
          .map(
            (item: { loc?: (string | number)[]; msg?: string }) =>
              `${(item.loc || []).join(".")}: ${item.msg || "invalid"}`
          )
          .join(" | ");
      }
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(res.status, detail, code);
  }

  return (await res.json()) as T;
}

export function getApiBaseUrl(): string {
  return API_BASE;
}

export function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>("/api/v1/health");
}

export function fetchFixtures(): Promise<FixtureSummary[]> {
  return requestJson<FixtureSummary[]>("/api/v1/fixtures");
}

export function fetchFixtureInput(fixtureId: string): Promise<ObservationInput> {
  return requestJson<ObservationInput>(
    `/api/v1/fixtures/${encodeURIComponent(fixtureId)}`
  );
}

export function analyzeObservation(
  payload: unknown
): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>("/api/v1/reports/analyze", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchReportHistory(params?: {
  status?: string;
  q?: string;
  signal?: AbortSignal;
}): Promise<ReportSummaryItem[]> {
  const qs = new URLSearchParams();
  if (params?.status) qs.set("status", params.status);
  if (params?.q && params.q.trim()) qs.set("q", params.q.trim());
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<ReportSummaryItem[]>(`/api/v1/reports${suffix}`, {
    signal: params?.signal,
  });
}

export function fetchReportById(reportId: string): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>(
    `/api/v1/reports/${encodeURIComponent(reportId)}`
  );
}

export function fetchReportComparison(
  reportIdA: string,
  reportIdB: string
): Promise<ReportComparisonResponse> {
  const qs = new URLSearchParams({ a: reportIdA, b: reportIdB });
  return requestJson<ReportComparisonResponse>(
    `/api/v1/reports/compare?${qs.toString()}`
  );
}

export function submitTriage(
  reportId: string,
  body: {
    candidate_id: string;
    verdict: TriageVerdict;
    reviewer_label: string;
    note: string;
  }
): Promise<TriageRecord> {
  return requestJson<TriageRecord>(
    `/api/v1/reports/${encodeURIComponent(reportId)}/triage`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function fetchAiStatus(): Promise<AiStatusResponse> {
  return requestJson<AiStatusResponse>("/api/v1/ai/status");
}

export function fetchAiUsage(params?: {
  utc_month?: string;
  limit?: number;
}): Promise<AiUsageResponse> {
  const qs = new URLSearchParams();
  if (params?.utc_month) qs.set("utc_month", params.utc_month);
  if (params?.limit) qs.set("limit", String(params.limit));
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return requestJson<AiUsageResponse>(`/api/v1/ai/usage${suffix}`);
}

export function fetchReportBriefing(
  reportId: string
): Promise<BriefingResponse> {
  return requestJson<BriefingResponse>(
    `/api/v1/reports/${encodeURIComponent(reportId)}/briefing`
  );
}

export function generateReportBriefing(
  reportId: string
): Promise<BriefingResponse> {
  return requestJson<BriefingResponse>(
    `/api/v1/reports/${encodeURIComponent(reportId)}/briefing`,
    {
      method: "POST",
    }
  );
}

export function fetchDataLabStatus(): Promise<DataLabStatusResponse> {
  return requestJson<DataLabStatusResponse>("/api/v1/datalab/status");
}

export function fetchDataLabWorlds(): Promise<DataLabWorldsResponse> {
  return requestJson<DataLabWorldsResponse>("/api/v1/datalab/worlds");
}

export function analyzeDataLabWorld(body: {
  world_id: string;
  from_day?: number;
  to_day?: number;
}): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>("/api/v1/datalab/analyze", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function fetchRewardCases(
  reportId?: string
): Promise<RewardCasesResponse> {
  const qs = reportId ? `?report_id=${encodeURIComponent(reportId)}` : "";
  return requestJson<RewardCasesResponse>(`/api/v1/rewards/cases${qs}`);
}

export function seedRewardSample(): Promise<RewardCasesResponse> {
  return requestJson<RewardCasesResponse>("/api/v1/rewards/seed-sample", {
    method: "POST",
  });
}

export function submitRewardVerdict(
  caseId: string,
  body: {
    report_id: string;
    verdict: RewardVerdict;
    reviewer_label: string;
    note: string;
  }
): Promise<RewardVerdictRecord> {
  return requestJson<RewardVerdictRecord>(
    `/api/v1/rewards/cases/${encodeURIComponent(caseId)}/verdict`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function fetchTrendSources(): Promise<TrendSourcesResponse> {
  return requestJson<TrendSourcesResponse>("/api/v1/trends/sources");
}

export function fetchTrendSnapshot(params: {
  source_type: "synthetic" | "datalab";
  source_id: string;
  days?: number;
}): Promise<TrendSnapshotResponse> {
  const qs = new URLSearchParams({
    source_type: params.source_type,
    source_id: params.source_id,
    days: String(params.days ?? 14),
  });
  return requestJson<TrendSnapshotResponse>(
    `/api/v1/trends/snapshot?${qs.toString()}`
  );
}

export function generateTrendBriefing(body: {
  source_type: "synthetic" | "datalab";
  source_id: string;
  days: number;
}): Promise<TrendSnapshotResponse> {
  return requestJson<TrendSnapshotResponse>("/api/v1/trends/briefing", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function fetchProposalContext(params: {
  source_type: "synthetic" | "datalab";
  source_id: string;
  days?: number;
}): Promise<ProposalContextResponse> {
  const qs = new URLSearchParams({
    source_type: params.source_type,
    source_id: params.source_id,
    days: String(params.days ?? 14),
  });
  return requestJson<ProposalContextResponse>(
    `/api/v1/proposals/context?${qs.toString()}`
  );
}

export function generateEventProposals(body: {
  source_type: "synthetic" | "datalab";
  source_id: string;
  days: number;
}): Promise<ProposalContextResponse> {
  return requestJson<ProposalContextResponse>("/api/v1/proposals/generate", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function submitProposalDecision(body: {
  snapshot_id: string;
  proposal_id: string;
  proposal_title: string;
  decision: ProposalDecisionType;
  reviewer_label: string;
  note: string;
}): Promise<ProposalDecisionRecord> {
  return requestJson<ProposalDecisionRecord>("/api/v1/proposals/decisions", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

// Stage 1: Ops Runs & Policy API
export function fetchOpsPolicy(): Promise<OpsPolicy> {
  return requestJson<OpsPolicy>("/api/v1/ops-runs/policy");
}

export function fetchOpsRuns(limit = 50): Promise<{ runs: OpsRunSummaryItem[] }> {
  return requestJson<{ runs: OpsRunSummaryItem[] }>(
    `/api/v1/ops-runs?limit=${limit}`
  );
}

export function fetchOpsRunDetail(runId: string): Promise<OpsRunDetailResponse> {
  return requestJson<OpsRunDetailResponse>(
    `/api/v1/ops-runs/${encodeURIComponent(runId)}`
  );
}

export function createOpsRun(
  body: OpsRunCreateRequest
): Promise<OpsRunDetailResponse> {
  return requestJson<OpsRunDetailResponse>("/api/v1/ops-runs", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function saveOpsRunDraft(
  runId: string,
  body: { actor_label: string; note: string; content: OpsDraftContent }
): Promise<OpsRunDetailResponse> {
  return requestJson<OpsRunDetailResponse>(
    `/api/v1/ops-runs/${encodeURIComponent(runId)}/drafts`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function simulateOpsRunRewards(
  runId: string,
  body: {
    segment?: string;
    start_day?: number;
    end_day?: number;
    rewards: { item_id: string; qty_per_user: number }[];
    reward_multiplier?: number;
    estimated_target_users?: number;
  }
): Promise<OpsSimulateResponse> {
  return requestJson<OpsSimulateResponse>(
    `/api/v1/ops-runs/${encodeURIComponent(runId)}/simulate`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function submitOpsRunDecision(
  runId: string,
  body: {
    action: "approve" | "reject" | "request_changes";
    actor_label: string;
    note: string;
  }
): Promise<OpsRunDetailResponse> {
  return requestJson<OpsRunDetailResponse>(
    `/api/v1/ops-runs/${encodeURIComponent(runId)}/decision`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function applyOpsRun(
  runId: string,
  body: { actor_label: string; note: string }
): Promise<OpsRunDetailResponse> {
  return requestJson<OpsRunDetailResponse>(
    `/api/v1/ops-runs/${encodeURIComponent(runId)}/apply`,
    {
      method: "POST",
      body: JSON.stringify(body),
    }
  );
}

export function getOpsRunExportUrl(
  runId: string,
  doc: "notice" | "plan",
  actorLabel = "liveops-lead"
): string {
  const qs = new URLSearchParams({ doc, actor_label: actorLabel });
  return `${API_BASE}/api/v1/ops-runs/${encodeURIComponent(runId)}/export?${qs.toString()}`;
}
