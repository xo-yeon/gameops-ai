export type ObservationSource = "synthetic" | "approved_readonly";

export interface ObservationUser {
  user_id: string;
  segment: string;
}

export interface ObservationAnnotation {
  annotation_id: string;
  type: "patch" | "event" | "maintenance";
  virtual_tick: number;
  label: string;
  game_version?: string | null;
}

export interface SessionStartedEvent {
  event_id: string;
  event_type: "session_started";
  virtual_tick: number;
  user_id: string;
  game_version: string;
  payload: {
    session_id: string;
  };
}

export interface CurrencyChangedEvent {
  event_id: string;
  event_type: "currency_changed";
  virtual_tick: number;
  user_id: string;
  game_version: string;
  payload: {
    transaction_id: string;
    currency: string;
    delta: number;
    balance_after: number;
    source: string;
  };
}

export type ObservationEvent = SessionStartedEvent | CurrencyChangedEvent;

export interface ObservationInput {
  schema_version: "portfolio-observations-1";
  source: ObservationSource;
  dataset_label?: string | null;
  epoch_start_utc?: string | null;
  until_tick: number;
  users: ObservationUser[];
  annotations?: ObservationAnnotation[];
  events: ObservationEvent[];
}

export interface FixtureSummary {
  fixture_id: string;
  filename: string;
  dataset_label: string;
  source: string;
  event_count: number;
  completed_utc_days: number;
  has_partial_day: boolean;
}

export interface DailyMetric {
  day_index: number;
  utc_date: string;
  is_partial: boolean;
  dau: number;
  session_count: number;
  currency_supply: number;
  currency_sink: number;
  net_currency_delta: number;
  supply_per_active_user: number;
  top1_user_supply_share: number;
  top1_user_id: string | null;
  game_versions: string[];
  annotations: ObservationAnnotation[];
}

export interface TransportRetryDuplicate {
  transaction_id: string;
  event_ids: string[];
  reason: string;
}

export interface BusinessRewardDuplicate {
  user_id: string;
  source: string;
  delta: number;
  event_ids: string[];
  transaction_ids: string[];
  tick_gap_seconds: number;
}

export interface LedgerBalanceMismatch {
  user_id: string;
  currency: string;
  event_id: string;
  previous_event_id: string;
  expected_balance: number;
  observed_balance: number;
}

export interface DataQualityReport {
  transport_retry_duplicates: TransportRetryDuplicate[];
  business_reward_duplicates: BusinessRewardDuplicate[];
  ledger_balance_mismatches: LedgerBalanceMismatch[];
  out_of_window_events: string[];
}

export interface AnomalyCandidate {
  candidate_id: string;
  category:
    | "activity_drop"
    | "currency_supply_surge"
    | "supply_concentration"
    | "sink_ratio_drop"
    | "business_reward_duplicate"
    | "ledger_balance_mismatch"
    | "insufficient_data";
  severity: "info" | "medium" | "high";
  title: string;
  summary: string;
  baseline_value: number | string | null;
  recent_value: number | string | null;
  evidence_event_ids: string[];
  temporal_context: string[];
  uncertainty: string;
  recommended_checks: string[];
}

export type ReportStatus = "normal" | "review_needed" | "insufficient_data";

export interface ReviewReport {
  schema_version: "gameops-review-report-1";
  report_id: string;
  generated_at_utc: string;
  engine_version: string;
  input_sha256: string;
  input_source: ObservationSource;
  dataset_label: string | null;
  epoch_start_utc: string | null;
  status: ReportStatus;
  observation_window: {
    until_tick: number;
    completed_utc_days: number;
    has_partial_day: boolean;
    partial_day_utc: string | null;
    total_events: number;
    deduped_events: number;
  };
  metric_definitions: Record<string, string>;
  daily_metrics: DailyMetric[];
  data_quality: DataQualityReport;
  anomaly_candidates: AnomalyCandidate[];
  limitations: string[];
}

export type TriageVerdict =
  | "false_positive"
  | "needs_investigation"
  | "intended_patch"
  | "ingestion_bug";

export interface TriageRecord {
  id: number;
  report_id: string;
  candidate_id: string;
  verdict: TriageVerdict;
  reviewer_label: string;
  note: string;
  created_at_utc: string;
}

export interface AnalyzeResponse {
  report: ReviewReport;
  triage_records: TriageRecord[];
  evidence_events: ObservationEvent[] | null;
  persisted: boolean;
}

export interface ReportSummaryItem {
  report_id: string;
  dataset_label: string | null;
  input_source: string;
  status: ReportStatus;
  engine_version: string;
  input_sha256: string;
  anomaly_count: number;
  triage_count: number;
  generated_at_utc: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  engine_version: string;
  db_dialect: string;
}

export interface DailyMetricDiffRow {
  day_index: number;
  utc_date_a: string | null;
  utc_date_b: string | null;
  is_partial_a: boolean;
  is_partial_b: boolean;
  dau_a: number | null;
  dau_b: number | null;
  dau_delta: number | null;
  supply_a: number | null;
  supply_b: number | null;
  supply_delta: number | null;
  sink_a: number | null;
  sink_b: number | null;
  sink_delta: number | null;
  top1_share_a: number | null;
  top1_share_b: number | null;
}

export interface AnomalyDiffItem {
  change: "added" | "removed" | "persisted";
  category: AnomalyCandidate["category"];
  candidate_a: AnomalyCandidate | null;
  candidate_b: AnomalyCandidate | null;
}

export interface ReportComparisonResponse {
  report_a: ReviewReport;
  report_b: ReviewReport;
  warnings: string[];
  daily_metric_diffs: DailyMetricDiffRow[];
  anomaly_diffs: AnomalyDiffItem[];
  limitations: string[];
}

export interface BriefingFinding {
  candidate_id: string;
  explanation: string;
  possible_causes: string[];
  recommended_checks: string[];
  evidence_event_ids: string[];
}

export interface BriefingContent {
  summary: string;
  findings: BriefingFinding[];
  limitations: string[];
}

export interface AiBudgetSummary {
  utc_month: string;
  monthly_cap_krw: number;
  month_spent_krw: number;
  month_remaining_krw: number;
  usd_krw_rate: number;
  is_estimate: boolean;
}

export interface AiStatusResponse {
  enabled: boolean;
  key_configured: boolean;
  ready: boolean;
  provider: string;
  model: string;
  prompt_version: string;
  budget: AiBudgetSummary;
  reason: string | null;
}

export interface BriefingMetadata {
  report_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_tokens: number;
  output_tokens: number;
  estimated_usd: number;
  estimated_krw: number;
  usd_krw_rate: number;
  cached: boolean;
  created_at_utc: string;
  is_estimate: boolean;
}

export interface BriefingResponse {
  briefing: BriefingContent | null;
  metadata: BriefingMetadata | null;
  ai_status: AiStatusResponse;
}

export interface DataLabWorld {
  world_id: string;
  name: string;
  epoch_start_utc: string;
  next_day_index: number;
}

export interface DataLabStatusResponse {
  configured: boolean;
  base_url_configured: boolean;
  read_key_configured: boolean;
  reason: string | null;
}

export interface DataLabWorldsResponse {
  worlds: DataLabWorld[];
}

export interface AiCallLedgerItem {
  id: number;
  called_at_utc: string;
  utc_month: string;
  report_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_tokens: number | null;
  output_tokens: number | null;
  reserved_usd: number;
  reserved_krw: number;
  actual_usd: number | null;
  actual_krw: number | null;
  effective_krw: number;
  usd_krw_rate: number;
  status: string;
  error_code: string | null;
}

export interface AiUsageResponse {
  ai_status: AiStatusResponse;
  total_calls_in_month: number;
  succeeded_calls_in_month: number;
  ledger: AiCallLedgerItem[];
}

export type RewardVerdict =
  | "normal_grant"
  | "log_duplicate_only"
  | "actual_duplicate_grant"
  | "insufficient_record";

export interface RewardTxDetail {
  event_id: string;
  transaction_id: string;
  virtual_tick: number;
  utc_time: string;
  user_id: string;
  source: string;
  currency: string;
  delta: number;
  balance_before: number | null;
  balance_after: number;
  game_version: string;
}

export interface RewardTimelineItem {
  event_id: string;
  transaction_id: string;
  virtual_tick: number;
  utc_time: string;
  source: string;
  currency: string;
  delta: number;
  balance_after: number;
  is_highlighted: boolean;
  flag: string | null;
}

export interface RewardVerdictRecord {
  id: number;
  report_id: string;
  case_id: string;
  verdict: RewardVerdict;
  mapped_general_verdict: string;
  reviewer_label: string;
  note: string;
  created_at_utc: string;
}

export interface RewardReviewCase {
  case_id: string;
  report_id: string;
  suggested_classification: RewardVerdict;
  classification_reason: string;
  user_id: string;
  source: string;
  currency: string;
  amount: number;
  tick_gap_seconds: number;
  same_transaction_id: boolean;
  balance_assessment: string;
  left_tx: RewardTxDetail;
  right_tx: RewardTxDetail;
  timeline: RewardTimelineItem[];
  verdicts: RewardVerdictRecord[];
}

export interface RewardCasesResponse {
  report_id: string | null;
  dataset_label: string | null;
  verdict_mapping_note: string;
  cases: RewardReviewCase[];
}

export interface TrendMetricDefinition {
  numerator: string;
  denominator: string;
  period: string;
  caveat: string;
}

export interface TrendMetricSummary {
  metric_id: string;
  label: string;
  unit: string;
  available: boolean;
  unavailable_reason: string | null;
  definition: TrendMetricDefinition;
  latest_value: number | null;
  yesterday_value: number | null;
  prev_7d_avg: number | null;
  vs_yesterday_delta: number | null;
  vs_yesterday_pct: number | null;
  vs_7d_avg_delta: number | null;
  vs_7d_avg_pct: number | null;
  priority_score: number;
  priority_rank: number | null;
}

export interface TrendDailyPoint {
  day_index: number;
  utc_date: string;
  dau: number | null;
  sessions: number | null;
  currency_supply: number | null;
  currency_sink: number | null;
  stage_attempts: number | null;
  stage_failures: number | null;
  stage_failure_rate: number | null;
  purchase_count: number | null;
  purchase_amount_usd: number | null;
  active_events: string[];
  patches: string[];
}

export interface TrendPriorityItem {
  rank: number;
  metric_id: string;
  label: string;
  direction: "up" | "down" | "warning";
  latest_value: number | null;
  unit: string;
  vs_yesterday_pct: number | null;
  vs_7d_avg_pct: number | null;
  reason: string;
}

export interface LiveOpsEventSummary {
  liveops_id: string;
  event_kind: string;
  title: string;
  start_day: number;
  end_day: number;
  reward_multiplier: number;
}

export interface PatchSummary {
  patch_id: string;
  game_version: string;
  release_day: number;
  title: string;
  notes: string;
}

export interface TrendSnapshot {
  snapshot_id: string;
  source_type: "synthetic" | "datalab";
  source_id: string;
  world_name: string;
  epoch_start_utc: string;
  window_days: number;
  latest_day_index: number | null;
  latest_utc_date: string | null;
  is_insufficient_data: boolean;
  data_warnings: string[];
  metrics: TrendMetricSummary[];
  priority_items: TrendPriorityItem[];
  daily_series: TrendDailyPoint[];
  liveops_events: LiveOpsEventSummary[];
  patches: PatchSummary[];
  limitations: string[];
}

export interface TrendSourceItem {
  source_type: "synthetic" | "datalab";
  source_id: string;
  name: string;
  description: string;
  available_days: number;
}

export interface TrendSourcesResponse {
  synthetic_presets: TrendSourceItem[];
  datalab_configured: boolean;
  datalab_worlds: TrendSourceItem[];
  datalab_error: string | null;
}

export interface TrendNotableChange {
  metric_id: string;
  latest_value: number;
  reference_value: number | null;
  change_description: string;
}

export interface TrendBriefingContent {
  summary: string;
  notable_changes: TrendNotableChange[];
  cause_hypotheses: string[];
  recommended_checks: string[];
  limitations: string[];
}

export interface TrendBriefingMetadata {
  snapshot_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_tokens: number;
  output_tokens: number;
  estimated_usd: number;
  estimated_krw: number;
  usd_krw_rate: number;
  cached: boolean;
  created_at_utc: string;
  is_estimate: boolean;
}

export interface TrendSnapshotResponse {
  snapshot: TrendSnapshot;
  briefing: TrendBriefingContent | null;
  metadata: TrendBriefingMetadata | null;
  ai_status: AiStatusResponse;
}

export type ProposalDecisionType = "adopted" | "deferred" | "rejected";

export interface EventProposalItem {
  proposal_id: string;
  event_type: string;
  title: string;
  target_segment: string;
  duration_days: number;
  target_metric_id: string;
  evidence_metric_ids: string[];
  evidence_event_ids: string[];
  rationale: string;
  risks: string[];
  verification_plan: string;
}

export interface EventProposalContent {
  summary: string;
  insufficient_data: boolean;
  proposals: EventProposalItem[];
  limitations: string[];
}

export interface ProposalMetadata {
  snapshot_id: string;
  provider: string;
  model: string;
  prompt_version: string;
  input_tokens: number;
  output_tokens: number;
  estimated_usd: number;
  estimated_krw: number;
  usd_krw_rate: number;
  cached: boolean;
  created_at_utc: string;
  is_estimate: boolean;
}

export interface ProposalDecisionRecord {
  id: number;
  snapshot_id: string;
  proposal_id: string;
  proposal_title: string;
  decision: ProposalDecisionType;
  reviewer_label: string;
  note: string;
  created_at_utc: string;
}

export interface ProposalContextResponse {
  snapshot: TrendSnapshot;
  is_insufficient_for_proposals: boolean;
  insufficient_reason: string | null;
  content: EventProposalContent | null;
  metadata: ProposalMetadata | null;
  decisions: ProposalDecisionRecord[];
  ai_status: AiStatusResponse;
}

// Stage 1: Ops Policy, LangGraph Runs, Mock Ops
export type OpsRunStatus =
  | "collecting"
  | "drafting"
  | "validating"
  | "needs_human_edit"
  | "awaiting_approval"
  | "approved"
  | "rejected"
  | "applying"
  | "applied"
  | "apply_failed";

export interface PolicyItem {
  item_id: string;
  name: string;
  value: number;
  max_per_user_per_event: number;
  usable_min_level: number;
}

export interface SegmentRule {
  label: string;
  guaranteed_min_level: number;
  estimated_dau_ratio: number;
}

export interface OpsPolicy {
  schema_version: string;
  source: string;
  currency_unit: string;
  items: PolicyItem[];
  per_user_value_cap: number;
  event_total_value_cap: number;
  max_duration_days: number;
  max_concurrent_events: number;
  no_overlap_same_kind: boolean;
  segments: string[];
  segment_rules: Record<string, SegmentRule>;
  event_kinds: string[];
  numeric_proper_nouns: string[];
}

export interface RewardGrantItem {
  item_id: string;
  qty_per_user: number;
}

export interface OpsEventConfig {
  event_kind: string;
  segment: string;
  start_day: number;
  end_day: number;
  rewards: RewardGrantItem[];
  reward_multiplier: number;
}

export interface PolicyViolation {
  code: string;
  field: string;
  message: string;
  limit: number | string | null;
  actual: number | string | null;
}

export interface RewardTableRow {
  item_id: string;
  item_name: string;
  qty_per_user: number;
  unit_value: number;
  per_user_value: number;
  estimated_target_users: number;
  total_value: number;
  source: string;
  needs_confirmation: boolean;
}

export interface RewardComputation {
  currency_unit: string;
  segment: string;
  segment_label: string;
  estimated_target_users: number;
  estimated_dau_basis: number;
  segment_ratio: number;
  per_user_total_value: number;
  event_total_value: number;
  rows: RewardTableRow[];
  needs_confirmation: boolean;
  source_note: string;
}

export interface OpsRunCreateRequest {
  kind?: "event_plan";
  event_kind: string;
  goal_memo: string;
  segment: string;
  start_day: number;
  duration_days: number;
  per_user_budget_cap: number | null;
  event_total_budget_cap: number | null;
  source_type: "synthetic" | "datalab";
  source_id: string;
  window_days: number;
  demo_mode?: boolean;
}

export interface OpsDraftPlanFields {
  background: string;
  target_metric_id: string;
  target_description: string;
  participation_condition: string;
  risks: string[];
  success_check_plan: string;
  prelaunch_checklist: string[];
}

export interface OpsDraftContent {
  plan: OpsDraftPlanFields;
  config: OpsEventConfig;
}

export interface OpsDraftVersionItem {
  id: number;
  version: number;
  author: "ai" | "human";
  content: OpsDraftContent;
  violations: PolicyViolation[];
  created_at_utc: string;
}

export interface OpsRunStepItem {
  id: number;
  step: string;
  status: string;
  started_at_utc: string;
  ended_at_utc: string;
  duration_ms: number;
  ai_ledger_id: number | null;
  error_code: string | null;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_krw: number | null;
}

export interface OpsRenderedDocuments {
  author: "ai" | "code_template";
  templates: {
    internal_plan_summary: string;
    internal_plan_body: string;
    user_notice_title: string;
    user_notice_body: string;
    user_notice_cautions: string[];
  };
  internal_plan_md: string;
  user_notice_md: string;
  placeholders_resolved: Record<string, string>;
}

export interface OpsApplyResult {
  idempotency_key: string;
  attempts: number;
  status: "applied" | "apply_failed";
  mock_event_id: number | null;
  applied_at_utc: string | null;
  error_message: string | null;
}

export interface OpsAuditLogItem {
  id: number;
  actor_label: string;
  action: string;
  note: string;
  created_at_utc: string;
}

export interface OpsRunContextSnapshot {
  snapshot_id: string;
  world_name: string;
  latest_utc_date: string | null;
  latest_day_index: number;
  window_days: number;
  baseline_dau: number;
  latest_dau: number | null;
  dau_avg_7d: number | null;
  stage_failure_rate: number | null;
  currency_supply: number | null;
  currency_sink: number | null;
  purchase_amount_usd: number | null;
  existing_events: {
    event_id: string;
    event_kind: string;
    title: string;
    start_day: number;
    end_day: number;
  }[];
}

export interface OpsRunSummaryItem {
  run_id: string;
  kind: string;
  status: OpsRunStatus;
  source_type: string;
  source_id: string;
  snapshot_id: string | null;
  event_kind: string;
  segment: string;
  rewrite_count: number;
  total_ai_krw: number;
  created_at_utc: string;
  updated_at_utc: string;
}

export interface OpsRunDetailResponse {
  run_id: string;
  kind: string;
  status: OpsRunStatus;
  request: OpsRunCreateRequest;
  source_type: string;
  source_id: string;
  snapshot_id: string | null;
  rewrite_count: number;
  context: OpsRunContextSnapshot | null;
  steps: OpsRunStepItem[];
  drafts: OpsDraftVersionItem[];
  latest_violations: PolicyViolation[];
  reward_table: RewardComputation | null;
  documents: OpsRenderedDocuments | null;
  apply_result: OpsApplyResult | null;
  audit_log: OpsAuditLogItem[];
  total_input_tokens: number;
  total_output_tokens: number;
  total_ai_krw: number;
  total_duration_ms: number;
  ai_status: AiStatusResponse;
  created_at_utc: string;
  updated_at_utc: string;
}

export interface OpsSimulateResponse {
  passed: boolean;
  violations: PolicyViolation[];
  reward_table: RewardComputation;
}
