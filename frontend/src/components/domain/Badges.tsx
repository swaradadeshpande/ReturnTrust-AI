import { Badge, type Tone } from "@/components/ui/Badge";
import { CASE_STATUS_LABEL, DECISION_META, levelFromScore, type RiskLevel } from "@/lib/risk";
import { formatScore, humanize } from "@/lib/format";
import type { CaseStatus, Decision } from "@/types/api";

const LEVEL_TONE: Record<RiskLevel, Tone> = { low: "teal", medium: "amber", high: "orange", critical: "red" };
const LEVEL_LABEL: Record<RiskLevel, string> = { low: "Low", medium: "Medium", high: "High", critical: "Critical" };

export function RiskBadge({ score }: { score: number }) {
  const level = levelFromScore(score);
  return <Badge tone={LEVEL_TONE[level]}>{LEVEL_LABEL[level]} · {formatScore(score)}</Badge>;
}
export function DecisionBadge({ decision }: { decision: Decision | string }) {
  const meta = DECISION_META[decision as Decision];
  return <Badge tone={meta ? LEVEL_TONE[meta.level] : "neutral"}>{meta?.label ?? humanize(decision)}</Badge>;
}
const STATUS_TONE: Record<string, Tone> = { NEW: "brand", HIGH_RISK: "red", HUMAN_REVIEW: "accent", RESOLVED: "teal" };
export function StatusBadge({ status }: { status: CaseStatus | null | undefined }) {
  if (!status) return <span className="text-faint">—</span>;
  return <Badge tone={STATUS_TONE[status] ?? "neutral"}>{CASE_STATUS_LABEL[status] ?? humanize(status)}</Badge>;
}
export function SeverityBadge({ severity }: { severity: string }) {
  const tone: Tone = severity === "high" ? "red" : severity === "medium" ? "amber" : "neutral";
  return <Badge tone={tone}>{humanize(severity)}</Badge>;
}
const TRUST_TONE: Record<string, Tone> = { LOW_RISK: "teal", NORMAL: "brand", WATCH: "amber", REVIEW: "orange", HIGH_RISK: "red" };
export function TrustBadge({ state }: { state: string }) {
  return <Badge tone={TRUST_TONE[state] ?? "neutral"}>{humanize(state)}</Badge>;
}
