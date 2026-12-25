import { ShieldCheck, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { humanize } from "@/lib/format";
import type { Intervention } from "@/types/api";

const TONE = { none: "neutral", low: "teal", medium: "amber", high: "orange" } as const;

export function InterventionCard({ intervention }: { intervention: Intervention }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone="brand"><ShieldCheck className="h-3.5 w-3.5" />{humanize(intervention.intervention)}</Badge>
        {intervention.secondary_recommendation && <Badge tone="accent">+ {humanize(intervention.secondary_recommendation)}</Badge>}
        {intervention.requires_human_approval && <Badge tone="red"><UserCheck className="h-3.5 w-3.5" />Human approval required</Badge>}
      </div>
      <p className="text-sm text-ink">{intervention.reason}</p>
      <div className="grid grid-cols-2 gap-2 text-xs">
        <div className="rounded-lg bg-canvas p-3"><p className="text-muted">Customer friction</p>
          <Badge className="mt-1" tone={TONE[intervention.estimated_customer_friction as keyof typeof TONE] ?? "neutral"}>{humanize(intervention.estimated_customer_friction)}</Badge></div>
        <div className="rounded-lg bg-canvas p-3"><p className="text-muted">Merchant protection</p>
          <Badge className="mt-1" tone="teal">{humanize(intervention.estimated_merchant_protection)}</Badge></div>
      </div>
      {intervention.triggering_signals.length > 0 && (
        <p className="text-xs text-muted">Signals: {intervention.triggering_signals.join(", ")}</p>
      )}
    </div>
  );
}
