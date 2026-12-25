import { Link } from "react-router-dom";
import { ExternalLink } from "lucide-react";
import type { ScoreResult } from "@/types/api";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { ScoreRing } from "./ScoreRing";
import { DecisionBadge } from "./Badges";
import { ShapBars } from "./ShapBars";
import { DecompositionBars } from "./Decomposition";
import { InterventionCard } from "./InterventionCard";
import { Explanation } from "./Explanation";
import { Badge } from "@/components/ui/Badge";
import { DECISION_META } from "@/lib/risk";

/** The full result of scoring one return: score, decision, SHAP drivers, decomposition and explanation. */
export function ScoreResultView({ result, persisted }: { result: ScoreResult; persisted?: boolean }) {
  const meta = DECISION_META[result.decision];
  return (
    <div className="space-y-4">
      <Card>
        <CardBody className="flex flex-wrap items-center gap-6">
          <ScoreRing value={result.risk_score} label="Risk score" />
          <div className="min-w-0 flex-1 space-y-2">
            <div className="flex flex-wrap items-center gap-2"><DecisionBadge decision={result.decision} />
              {result.requires_human_confirmation && <Badge tone="red">Human confirmation required</Badge>}
              {!persisted && <Badge tone="neutral">Simulation — nothing saved</Badge>}</div>
            <p className="text-sm text-muted">{meta?.description}</p>
            <p className="text-xs text-faint">Model {result.model_version} · flag threshold {(result.threshold_used * 100).toFixed(0)}</p>
            {persisted && result.case_id && (
              <div className="flex flex-wrap gap-3 pt-1 text-sm">
                <Link to={`/cases/${result.case_id}`} className="inline-flex items-center gap-1 font-medium text-brand-700 hover:underline">Open case {result.case_id}<ExternalLink className="h-3.5 w-3.5" /></Link>
                <Link to={`/explain/${result.case_id}`} className="font-medium text-brand-700 hover:underline">Full explanation</Link>
              </div>
            )}
          </div>
        </CardBody>
      </Card>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card><CardHeader title="Why this score" subtitle="Top SHAP drivers" /><CardBody><ShapBars drivers={result.top_risk_drivers} /></CardBody></Card>
        <Card><CardHeader title="Risk by group" /><CardBody><DecompositionBars data={result.risk_decomposition} /></CardBody></Card>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card><CardHeader title="Recommended intervention" /><CardBody><InterventionCard intervention={result.intervention} /></CardBody></Card>
        <Card><CardHeader title="Explanation" /><CardBody><Explanation reason={result.human_readable_reason} action={result.suggested_merchant_action} source={result.explanation_source} /></CardBody></Card>
      </div>
    </div>
  );
}
