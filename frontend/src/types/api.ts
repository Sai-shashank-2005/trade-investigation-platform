export type Role = "viewer" | "analyst" | "admin";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type InvestigationStatus =
  | "open"
  | "in_review"
  | "escalated"
  | "resolved_confirmed"
  | "resolved_false_positive";

export type OnboardingStatus = "NOT_STARTED" | "IN_PROGRESS" | "COMPLETED" | "SKIPPED";

export type SimulationScenario =
  | "normal"
  | "high_frequency"
  | "unusual_amounts"
  | "repeated_patterns"
  | "structuring"
  | "mixed";

export type SimulationStatus = "running" | "paused" | "stopped" | "completed";

export interface User {
  id: number;
  username: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface UserCreateInput {
  username: string;
  email: string;
  password: string;
  role: Role;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface TriggeredRule {
  code: string;
  severity: string;
  weight: number;
  message: string;
}

export interface FeatureContribution {
  feature: string;
  label: string;
  value: number;
  zscore: number;
}

export interface TradeExplanations {
  summary: string;
  scoring_policy?: string;
  top_reasons: string[];
  triggered_rules: TriggeredRule[];
  feature_contributions: FeatureContribution[];
  context_multiplier?: number;
}

export interface Transaction {
  id: number;
  external_trade_id: string;
  account_id: string;
  symbol: string;
  asset_class: string;
  side: "BUY" | "SELL";
  quantity: number;
  price: number;
  reference_price: number;
  notional_value: number;
  counterparty: string;
  jurisdiction: string;
  trade_timestamp: string;
  velocity_1h: number;
  order_to_trade_ratio: number;
  counterparty_risk: number;
  self_trade_ratio: number;
  ml_score: number;
  rule_score: number;
  hybrid_score: number;
  risk_level: RiskLevel;
  is_anomaly: boolean;
  model_version: string;
  explanations_json: TradeExplanations;
  features_json: Record<string, number>;
  source: "live" | "csv" | "simulation";
  is_simulated?: boolean;
  simulation_session_id?: string | null;
  simulation_scenario?: string | null;
  created_at: string;
}

export interface TransactionListResponse {
  total: number;
  items: Transaction[];
}

export interface LiveTradeInput {
  external_trade_id: string;
  account_id: string;
  symbol: string;
  asset_class: "EQUITY" | "CRYPTO" | "FX" | "DERIVATIVE" | "FIXED_INCOME";
  side: "BUY" | "SELL";
  quantity: number;
  price: number;
  reference_price?: number;
  asset_volatility?: number;
  counterparty: string;
  jurisdiction: string;
  trade_timestamp: string;
  velocity_1h: number;
  order_to_trade_ratio: number;
  counterparty_risk: number;
  self_trade_ratio: number;
}

export interface BatchRowError {
  row_number: number;
  external_trade_id: string | null;
  reason: string;
}

export interface CsvUploadResponse {
  filename: string;
  total_rows: number;
  inserted_count: number;
  skipped_duplicates: number;
  failed_count: number;
  anomaly_count: number;
  errors: BatchRowError[];
  results: Transaction[];
}

export interface Investigation {
  id: number;
  transaction_id: number;
  status: InvestigationStatus;
  priority: "low" | "medium" | "high" | "critical";
  title: string;
  notes: string;
  assigned_to_id: number | null;
  created_by_id: number | null;
  is_simulated?: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuditLogEntry {
  id: number;
  actor_id: number | null;
  actor_username: string;
  action: string;
  resource_type: string;
  resource_id: string;
  details_json: Record<string, unknown>;
  created_at: string;
}

export interface EvalMethodMetrics {
  threshold: number;
  precision: number;
  recall: number;
  f1: number;
  false_positive_rate: number;
  roc_auc: number;
  pr_auc: number;
  confusion_matrix: { tp: number; fp: number; tn: number; fn: number };
}

export interface AnalyticsOverview {
  total_transactions: number;
  anomaly_count: number;
  anomaly_rate: number;
  avg_hybrid_score: number;
  open_investigations: number;
  risk_distribution: Array<{ risk_level: RiskLevel; count: number }>;
  top_triggered_rules: Array<{ code: string; count: number }>;
  model_metadata: {
    model_version?: string;
    trained_at?: string;
    contamination?: number;
    splits?: Record<string, number>;
    calibration?: Record<string, number>;
  };
  evaluation_summary: {
    held_out_test?: {
      sample_count?: number;
      anomaly_count?: number;
      ml_only?: EvalMethodMetrics;
      hybrid_engine?: EvalMethodMetrics;
    };
  };
}

export interface OnboardingChecklistItem {
  id: string;
  title: string;
  description: string;
  target_tab: string;
  tour_id: string | null;
}

export interface OnboardingState {
  user_id: number;
  username: string;
  role: Role;
  onboarding_version: string;
  status: OnboardingStatus;
  current_step: number;
  role_changed: boolean;
  checklist: Record<string, boolean>;
  checklist_items: OnboardingChecklistItem[];
  updated_at: string;
}

export interface TestLabDatasetSpec {
  id: string;
  name: string;
  category: string;
  description: string;
  row_count: number;
  seed: number;
  expected_summary: string;
}

export interface TestLabColumnDef {
  column: string;
  type: string;
  required: boolean;
  description: string;
  example: string;
}

export interface TestLabCatalog {
  synthetic_disclosure: string;
  limits: { max_csv_upload_bytes: number; max_csv_rows: number };
  data_dictionary: TestLabColumnDef[];
  datasets: TestLabDatasetSpec[];
}

export interface SimulationEvent {
  seq: number;
  session_id: string;
  transaction_id: number | null;
  external_trade_id: string;
  account_id: string;
  symbol: string;
  asset_class: string;
  side: string;
  quantity: number;
  price: number;
  notional_value: number;
  stage: "received" | "validated" | "processing" | "analyzed" | "flagged" | "rejected";
  hybrid_score: number | null;
  ml_score: number | null;
  rule_score: number | null;
  risk_level: string | null;
  is_anomaly: boolean;
  explanation_summary: string | null;
  timestamp: string;
}

export interface SimulationSession {
  session_id: string;
  owner_id: number;
  owner_username: string;
  scenario: SimulationScenario;
  status: SimulationStatus;
  total_count: number;
  interval_ms: number;
  processed_count: number;
  flagged_count: number;
  normal_count: number;
  rejected_count: number;
  throughput_tps: number;
  score_histogram: Record<string, number>;
  recent_events: SimulationEvent[];
  started_at: string;
  updated_at: string;
}

export interface SimulationResetResult {
  stopped_sessions: number;
  deleted_transactions: number;
  deleted_investigations: number;
  production_rows_untouched: boolean;
}
