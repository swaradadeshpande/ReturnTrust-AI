import { useNavigate, useParams } from "react-router-dom";
import { Search } from "lucide-react";
import { casesApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Select } from "@/components/ui/Form";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { ScoreRing } from "@/components/domain/ScoreRing";
import { DecisionBadge } from "@/components/domain/Badges";
import { ShapBars } from "@/components/domain/ShapBars";
import { DecompositionBars } from "@/components/domain/Decomposition";
import { Explanation } from "@/components/domain/Explanation";
import { InterventionCard } from "@/components/domain/InterventionCard";
import { formatINR } from "@/lib/format";

/** Focused "why was this decided?" view for one case, with a picker to jump between cases. */
export default function ExplainPage() {
  const { caseId } = useParams();
  const navigate = useNavigate();
  const list = useAsync(() => casesApi.listCases({ limit: 200 }), []);
  const detail = useAsync(() => casesApi.getCase(caseId!), [caseId], !!caseId);

  return (
    <>
      <PageHeader title="Risk explanation" subtitle="See which signals pushed a return's risk up or down, and what the policy recommends." />
      <Card className="mb-4"><CardBody>
        <label htmlFor="case-picker" className="mb-1 block text-xs font-medium text-muted">Case</label>
        <Select id="case-picker" value={caseId ?? ""} onChange={(e) => e.target.value && navigate(`/explain/${e.target.value}`)} disabled={list.loading}>
          <option value="">{list.loading ? "Loading cases…" : "Choose a case to explain…"}</option>
          {list.data?.map((c) => <option key={c.case_id} value={c.case_id}>{c.case_id} · {c.customer_id} · risk {c.risk_score.toFixed(1)}</option>)}
        </Select>
        {list.error && <p role="alert" className="mt-2 text-sm text-risk-crit">{list.error}</p>}
      </CardBody></Card>

      {!caseId ? <Card><EmptyState icon={Search} title="Pick a case" message={list.data?.length === 0 ? "No cases yet — score a return first." : "Choose a case above to see its explanation."} /></Card>
        : detail.loading ? <Card><CardSkeleton /></Card>
        : detail.error || !detail.data ? <Card><ErrorState message={detail.error ?? "Not found"} onRetry={detail.reload} /></Card> : (
          <div className="space-y-4">
            <Card><CardBody className="flex flex-wrap items-center gap-6">
              <ScoreRing value={detail.data.risk.overall_score} label="Risk" />
              <div className="space-y-1"><DecisionBadge decision={detail.data.risk.decision} />
                <p className="text-sm text-muted">{detail.data.case_summary.product_category} · {formatINR(detail.data.case_summary.order_value)} · {detail.data.case_summary.return_reason}</p>
                <p className="text-xs text-faint">SHAP values are in model log-odds: they rank influence, they are not percentage points.</p></div>
            </CardBody></Card>
            <div className="grid gap-4 lg:grid-cols-2">
              <Card><CardHeader title="Feature contributions (SHAP)" /><CardBody><ShapBars drivers={detail.data.shap_drivers} /></CardBody></Card>
              <div className="space-y-4">
                <Card><CardHeader title="Risk by group" /><CardBody><DecompositionBars data={detail.data.risk.decomposition} /></CardBody></Card>
                <Card><CardHeader title="Recommended intervention" /><CardBody><InterventionCard intervention={detail.data.intervention} /></CardBody></Card>
              </div>
            </div>
            <Card><CardHeader title="Plain-language explanation" /><CardBody><Explanation reason={detail.data.recommended_action.reason} action={detail.data.recommended_action.suggested_merchant_action} source={detail.data.recommended_action.explanation_source} /></CardBody></Card>
          </div>)}
    </>
  );
}
