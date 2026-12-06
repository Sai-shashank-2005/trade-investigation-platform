export type Role = "viewer" | "analyst" | "admin";
export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type InvestigationStatus =
  | "open"
  | "in_review"
  | "escalated"
  | "resolved_confirmed"
  | "resolved_false_positive";

export interface User {
  id: number;
  username: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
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
  source: "live" | "csv";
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
  created_at: string;
  updated_at: string;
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
    splits?: { train_count: number; val_count: number; test_count: number };
  };
  evaluation_summary: {
    held_out_test?: {
      sample_count: number;
      anomaly_count: number;
      hybrid_engine?: {
        precision: number;
        recall: number;
        f1: number;
        roc_auc: number;
        false_positive_rate: number;
      };
    };
  };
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
