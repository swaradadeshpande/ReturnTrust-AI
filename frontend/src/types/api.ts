/**
 * Types mirror the JSON the FastAPI backend actually returns
 * (captured from the running API, not guessed).
 */

export type Role = "ADMIN" | "RISK_ANALYST" | "REVIEWER";

export type Permission =
  | "returns:read" | "returns:score" | "customers:read" | "cases:read" | "cases:assign"
  | "review:decide" | "analytics:read" | "analytics:advanced" | "intel:read"
  | "simulator:use" | "audit:read" | "model:read" | "demo:use" | "users:manage";

export type Decision = "APPROVE_RETURN" | "REQUIRE_INSPECTION_PROOF" | "DISABLE_COD" | "REJECT_RETURN";
export type CaseStatus = "NEW" | "HIGH_RISK" | "HUMAN_REVIEW" | "RESOLVED" | string;
export type ReviewerDecision =
  | "APPROVE" | "APPROVE_WITH_INSPECTION" | "REQUEST_MORE_EVIDENCE" | "REJECT"
  | "MARK_LEGITIMATE" | "MARK_CONFIRMED_ABUSE";
export type Outcome = "LEGITIMATE" | "CONFIRMED_ABUSE" | "UNCERTAIN";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  role_label: string;
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}
export interface Me extends User { permissions: Permission[] }
export interface TokenResponse { access_token: string; token_type: string; expires_in: number; user: Me }
export interface RoleInfo { role: Role; label: string; permissions: Permission[] }

/** Body of POST /api/returns/score and /api/simulator/whatif */
export interface ReturnRequestInput {
  customer_id?: string | null;
  device_id?: string | null;
  account_age_days: number;
  city_tier: string;
  city: string;
  pincode: string;
  payment_mode: string;
  product_category: string;
  order_value: number;
  days_to_return: number;
  return_reason: string;
  return_ratio_30d: number;
  cod_to_prepaid_ratio: number;
  device_id_user_count: number;
  category_risk_score: number;
  zip_code_fraud_rate: number;
}
export interface SampleReturn extends ReturnRequestInput { _source_label?: string }

export interface RiskDriver {
  feature: string;
  raw_feature: string;
  value: number | string;
  shap_contribution: number;
  category: "behavioral" | "transaction" | "network" | "product" | string;
}
export interface Decomposition { behavioral: number; transaction: number; network: number; product: number }
export interface Intervention {
  intervention: string;
  secondary_recommendation: string | null;
  reason: string;
  triggering_signals: string[];
  estimated_customer_friction: string;
  estimated_merchant_protection: string;
  requires_human_approval: boolean;
}
export interface ScoreResult {
  risk_score: number;
  decision: Decision;
  requires_human_confirmation: boolean;
  intervention: Intervention;
  risk_decomposition: Decomposition;
  top_risk_drivers: RiskDriver[];
  human_readable_reason: string;
  suggested_merchant_action: string;
  explanation_source: string;
  model_version: string;
  threshold_used: number;
  // present only when persisted (POST /returns/score)
  case_id?: string;
  customer_id?: string;
  return_id?: string;
  order_id?: string;
}

export interface ReturnRow {
  return_id: string; customer_id: string; order_id: string; product_category: string;
  payment_mode: string; return_reason: string; order_value: number; risk_score: number;
  decision: Decision; requires_human_confirmation: boolean; case_id: string | null;
  case_status: CaseStatus | null; created_at: string;
}
export interface ReturnDetail {
  return_id: string; customer_id: string; order_id: string; product_category: string;
  order_value: number; payment_mode: string; return_reason: string; risk_score: number;
  decision: Decision; case_id: string | null; case_status: CaseStatus | null;
}

export interface CaseRow {
  case_id: string; customer_id: string; order_id: string; return_id: string; risk_score: number;
  decision: Decision; reason: string; status: CaseStatus; timestamp: string;
  product_category: string; order_value: number; assigned_reviewer: string | null;
}
export interface TimelineEntry {
  return_id: string; timestamp: string; product_category: string; order_value: number;
  risk_score: number; decision: Decision; case_id: string | null; case_status: CaseStatus | null;
}
export interface PatternFinding {
  pattern_type: string; severity: string; evidence: string[]; confidence: number; recommended_review: boolean;
}
export interface RelatedAccount {
  related_customer_id: string; relation: string; shared_device_id: string;
  their_categories_returned: string[]; their_total_return_value: number;
}
export interface RelatedAccounts { customer_id: string; related_accounts: RelatedAccount[]; flag?: string | null; note?: string }
export interface HumanDecision {
  reviewer: string; decision: ReviewerDecision; notes: string | null;
  model_score_at_review: number | null; decided_at: string;
}
export interface CaseDetail {
  case_summary: {
    case_id: string; customer_id: string; order_id: string; return_id: string; product_category: string;
    return_reason: string; order_value: number; status: CaseStatus; assigned_reviewer: string | null; created_at: string;
  };
  risk: { overall_score: number; decision: Decision; requires_human_confirmation: boolean; decomposition: Decomposition };
  shap_drivers: { feature: string; value: string; shap_contribution: number; category: string }[];
  customer_timeline: TimelineEntry[];
  related_accounts: RelatedAccounts;
  patterns: PatternFinding[];
  model_info: { model_version: string; threshold: number };
  intervention: Intervention;
  recommended_action: { reason: string; suggested_merchant_action: string; explanation_source: string };
  human_decisions: HumanDecision[];
  feedback: { actual_outcome: Outcome; recorded_at: string } | null;
}

export interface CustomerRow {
  customer_id: string; city: string; account_age_days: number; total_returns: number;
  avg_risk_score: number; max_risk_score: number; total_return_value: number; last_return_at: string | null;
}
export interface CustomerList { total: number; items: CustomerRow[] }
export interface TrustProfile {
  customer_id: string; total_returns_observed: number; returns_last_7d: number; returns_last_30d: number;
  returns_last_90d: number; avg_order_value: number; avg_risk_score: number; high_value_return_count: number;
  suspicious_return_reason_count: number; confirmed_abuse_count: number; false_positive_count: number;
  legitimate_confirmed_count: number; trust_score: number; risk_state: string; data_scope_note: string;
}
export interface CustomerTimeline { customer_id: string; timeline: TimelineEntry[] }

export interface DashboardData {
  window_days: number; total_scored: number;
  decision_distribution: { decision: Decision; count: number }[];
  risk_histogram: { bin: string; count: number }[];
  volume_by_day: { date: string; total: number; high_risk: number }[];
  category_breakdown: { category: string; count: number; avg_risk_score: number; high_risk_count: number; total_value: number }[];
  payment_breakdown: { payment_mode: string; count: number; avg_risk_score: number }[];
  case_status_counts: { status: CaseStatus; count: number }[];
  top_open_cases: {
    case_id: string; customer_id: string; risk_score: number; decision: Decision; status: CaseStatus;
    order_value: number; product_category: string; assigned_reviewer: string | null;
  }[];
}
export interface ModelMetrics {
  precision: number; recall: number; f1: number; roc_auc?: number;
  TP: number; FP: number; FN: number; TN: number;
  fraud_loss_saved: number; fp_friction_cost: number; fn_loss: number; net_margin_saved: number;
}
export interface Overview {
  total_return_requests: number; high_risk_returns: number; returns_requiring_review: number;
  review_backlog: number; confirmed_abuse_count: number; potential_loss_prevented_live: number;
  false_positive_rate_live: number | null; false_positive_rate_note: string; average_risk_score: number; note: string;
  official_held_out_metrics: Financial;
}
export interface Financial {
  mode: string; split: { train: number; val: number; test: number; seed: number };
  flag_threshold: number; avg_return_item_value: number;
  assumptions: { customer_ltv_loss: number; manual_review_cost: number };
  ml: ModelMetrics; rule_baseline: Omit<ModelMetrics, "roc_auc">;
}
export interface Monitoring {
  status: string; flag: string; psi?: number | null;
  distribution?: { bin: string; reference: number; live: number }[];
  n_live: number; n_reference?: number; avg_score_live?: number; avg_score_reference?: number;
  high_risk_pct_live?: number; high_risk_pct_reference?: number; limitation?: string;
}
export interface CalibrationInfo {
  calibration: {
    brier_score: number; n_bins_populated: number; interpretation: string; caveat: string;
    calibration_curve: { bin_range: string; mean_predicted_score: number; observed_abuse_rate: number; count: number }[];
  };
  model_vs_human_outcomes: { n_reviewed: number; note: string; [k: string]: unknown };
}
export interface ModelInfo {
  current_version: string; dataset_version: string; feature_schema_version: string;
  flag_threshold: number; avg_return_item_value: number; n_features: number;
  registered_versions: { version: string; training_date: string; dataset_version: string; threshold: number; registered_at: string }[];
}
export interface PolicySimulation {
  mode: string;
  inputs: { threshold: number; customer_ltv_loss: number; manual_review_cost: number; avg_return_item_value: number };
  confusion_matrix: { TP: number; FP: number; FN: number; TN: number };
  standard_metrics: { precision: number; recall: number; f1: number; roc_auc: number };
  financial_impact: { fraud_loss_prevented: number; manual_review_cost: number; false_positive_cost: number; false_negative_loss: number; net_impact: number };
}

export interface NetworkCluster {
  cluster_size: number; customer_ids: string[]; shared_devices: string[];
  links: { customer_id: string; device_id: string }[];
  categories_involved: string[]; total_return_value: number; flag: string;
}
export interface NetworkOverview { clusters: NetworkCluster[]; cluster_count: number }
export interface PatternResult { customer_id: string; patterns: PatternFinding[] }

export interface AuditEvent {
  id: number; timestamp: string; actor: string; event_type: string; case_id: string | null;
  metadata: Record<string, unknown> | null;
}
export interface AuditPage {
  events: AuditEvent[]; total: number; available_event_types: string[]; available_actors: string[];
}
export interface HealthStatus { status: string; database: string; dialect?: string; model?: string; [k: string]: unknown }
