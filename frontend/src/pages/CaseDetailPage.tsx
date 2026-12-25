import { Link, useParams } from "react-router-dom";
import { UserPlus } from "lucide-react";
import { casesApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { ScoreRing } from "@/components/domain/ScoreRing";
import { DecisionBadge, StatusBadge } from "@/components/domain/Badges";
import { ShapBars } from "@/components/domain/ShapBars";
import { DecompositionBars } from "@/components/domain/Decomposition";
import { InterventionCard } from "@/components/domain/InterventionCard";
import { Explanation } from "@/components/domain/Explanation";
import { PatternsCard, RelatedAccountsCard, TimelineCard } from "@/components/domain/CaseEvidence";
import { ReviewPanel } from "@/components/domain/ReviewPanel";
import { FeedbackPanel } from "@/components/domain/FeedbackPanel";
import { formatDateTime, formatINR, humanize } from "@/lib/format";
import { errorMessage } from "@/lib/errors";
import { REVIEWER_DECISIONS } from "@/lib/risk";
import { useState } from "react";

export default function CaseDetailPage() {
  const { caseId = "" } = useParams();
  const { user, can } = useAuth();
  const toast = useToast();
  const [assigning, setAssigning] = useState(false);
  const c = useAsync(() => casesApi.getCase(caseId), [caseId]);

  if (c.loading && !c.data) return <div className="space-y-4"><Card><CardSkeleton height="h-28" /></Card><Card><CardSkeleton /></Card></div>;
  if (c.error || !c.data) {
    const notFound = c.error?.toLowerCase().includes("not found");
    return <Card>{notFound ? <EmptyState title="Case not found" message={`There is no case ${caseId}.`} action={<Link to="/cases"><Button variant="secondary">Back to cases</Button></Link>} /> : <ErrorState message={c.error ?? "Unknown error"} onRetry={c.reload} />}</Card>;
  }
  const d = c.data;
  const s = d.case_summary;
  const resolved = s.status === "RESOLVED";
  const mine = s.assigned_reviewer === user?.email;

  const claim = async () => {
    setAssigning(true);
    try { await casesApi.assignCase(s.case_id, user!.email); toast.success("Case assigned to you"); c.reload(); }
    catch (e) { toast.error("Couldn't assign the case", errorMessage(e)); } finally { setAssigning(false); }
  };

  return (
    <>
      <PageHeader title={`Case ${s.case_id}`} subtitle={<span>Return {s.return_id} · Order {s.order_id} · opened {formatDateTime(s.created_at)}</span>}
        actions={<><StatusBadge status={s.status} /><Link to={`/explain/${s.case_id}`}><Button variant="secondary" size="sm">Explanation view</Button></Link></>} />
      <div className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-3">
          <Card><CardBody className="flex items-center gap-5">
            <ScoreRing value={d.risk.overall_score} label="Risk" />
            <div className="space-y-2"><DecisionBadge decision={d.risk.decision} />{d.risk.requires_human_confirmation && <div><Badge tone="red">Human confirmation required</Badge></div>}
              <p className="text-xs text-faint">Model {d.model_info.model_version}</p></div>
          </CardBody></Card>
          <Card className="lg:col-span-2"><CardBody>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-4">
              <div><dt className="text-xs text-muted">Customer</dt><dd><Link to={`/customers/${s.customer_id}`} className="font-medium text-brand-700 hover:underline">{s.customer_id}</Link></dd></div>
              <div><dt className="text-xs text-muted">Item</dt><dd className="font-medium">{s.product_category}</dd></div>
              <div><dt className="text-xs text-muted">Order value</dt><dd className="font-medium">{formatINR(s.order_value)}</dd></div>
              <div><dt className="text-xs text-muted">Return reason</dt><dd className="font-medium">{s.return_reason}</dd></div>
              <div><dt className="text-xs text-muted">Assigned reviewer</dt><dd className="font-medium">{s.assigned_reviewer ?? <span className="text-faint">Unassigned</span>}</dd></div>
              <div><dt className="text-xs text-muted">Feedback outcome</dt><dd className="font-medium">{d.feedback ? humanize(d.feedback.actual_outcome) : <span className="text-faint">Not recorded</span>}</dd></div>
            </dl>
            {can("cases:assign") && !resolved && !mine && <Button className="mt-4" size="sm" variant="secondary" onClick={claim} loading={assigning}><UserPlus className="h-4 w-4" />Assign to me</Button>}
          </CardBody></Card>
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <Card><CardHeader title="Why this score" subtitle="SHAP feature contributions" /><CardBody><ShapBars drivers={d.shap_drivers} /></CardBody></Card>
          <div className="space-y-4">
            <Card><CardHeader title="Risk by group" /><CardBody><DecompositionBars data={d.risk.decomposition} /></CardBody></Card>
            <Card><CardHeader title="Explanation" /><CardBody><Explanation reason={d.recommended_action.reason} action={d.recommended_action.suggested_merchant_action} source={d.recommended_action.explanation_source} /></CardBody></Card>
          </div>
        </div>
        <Card><CardHeader title="Recommended intervention" /><CardBody><InterventionCard intervention={d.intervention} /></CardBody></Card>

        <div className="grid gap-4 lg:grid-cols-2"><PatternsCard patterns={d.patterns} /><RelatedAccountsCard data={d.related_accounts} /></div>
        <TimelineCard rows={d.customer_timeline} currentReturnId={s.return_id} />

        <Card>
          <CardHeader title="Review decisions" subtitle="Append-only history of human decisions on this case" />
          {d.human_decisions.length === 0 ? <EmptyState title="No decision yet" message="A reviewer's decision will appear here." /> : (
            <ul className="divide-y divide-line">{d.human_decisions.map((h, i) => (
              <li key={i} className="flex flex-wrap items-start justify-between gap-2 p-4 text-sm">
                <div><p className="font-medium">{REVIEWER_DECISIONS.find((x) => x.value === h.decision)?.label ?? humanize(h.decision)}</p>
                  {h.notes && <p className="mt-0.5 text-muted">{h.notes}</p>}<p className="mt-1 text-xs text-faint">by {h.reviewer}{h.model_score_at_review != null && ` · model score then: ${h.model_score_at_review.toFixed?.(1) ?? h.model_score_at_review}`}</p></div>
                <span className="text-xs text-muted">{formatDateTime(h.decided_at)}</span>
              </li>))}</ul>)}
        </Card>

        {can("review:decide") && (
          <div className="grid gap-4 lg:grid-cols-2">
            <Card><CardHeader title={resolved ? "Case resolved" : "Record your decision"} subtitle={resolved ? "No further decisions can be recorded." : "Recorded under your name and written to the audit log."} />
              <CardBody>{resolved ? <p className="text-sm text-muted">This case was resolved. Add the real-world outcome on the right, if known.</p> : <ReviewPanel caseId={s.case_id} onDone={c.reload} />}</CardBody></Card>
            <Card><CardHeader title="Actual outcome" subtitle="What really happened — used to measure the model against human judgement" />
              <CardBody><FeedbackPanel caseId={s.case_id} onDone={c.reload} /></CardBody></Card>
          </div>
        )}
      </div>
    </>
  );
}
