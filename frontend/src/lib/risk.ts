import type { Decision } from "@/types/api";

export type RiskLevel = "low" | "medium" | "high" | "critical";

/** Mirrors the backend decision → risk tier mapping (see risk/policy.py). */
export const DECISION_META: Record<Decision, { label: string; level: RiskLevel; description: string }> = {
  APPROVE_RETURN: { label: "Approve return", level: "low", description: "Low risk — process normally." },
  REQUIRE_INSPECTION_PROOF: { label: "Require inspection proof", level: "medium", description: "Moderate risk — ask for proof before refund." },
  DISABLE_COD: { label: "Disable COD", level: "high", description: "High risk — remove cash-on-delivery for this customer." },
  REJECT_RETURN: { label: "Reject / escalate", level: "critical", description: "Critical risk — human confirmation required." },
};

/** Same bands as the backend's legacy decision policy (score is 0-100; the flag threshold is 12). */
export function levelFromScore(score: number, flagThreshold = 12): RiskLevel {
  if (score < flagThreshold) return "low";
  if (score < 50) return "medium";
  if (score < 75) return "high";
  return "critical";
}

export const LEVEL_COLOR: Record<RiskLevel, string> = {
  low: "#0d9488", medium: "#d99a0b", high: "#e2751d", critical: "#d6334a",
};

export const CATEGORY_COLOR: Record<string, string> = {
  behavioral: "#7c5cf0", transaction: "#3b6cf0", network: "#14b8a6", product: "#d99a0b",
};

export const CASE_STATUS_LABEL: Record<string, string> = {
  NEW: "New", HIGH_RISK: "High risk", HUMAN_REVIEW: "In review", RESOLVED: "Resolved",
};

export const REVIEWER_DECISIONS = [
  { value: "APPROVE", label: "Approve return", hint: "Refund normally." },
  { value: "APPROVE_WITH_INSPECTION", label: "Approve with inspection", hint: "Refund after the item is inspected." },
  { value: "REQUEST_MORE_EVIDENCE", label: "Request more evidence", hint: "Keeps the case open for the customer to respond." },
  { value: "REJECT", label: "Reject return", hint: "Deny the refund." },
  { value: "MARK_LEGITIMATE", label: "Mark legitimate", hint: "Customer is genuine — counts towards their trust." },
  { value: "MARK_CONFIRMED_ABUSE", label: "Confirm abuse", hint: "Customer is abusing returns — lowers their trust." },
] as const;
