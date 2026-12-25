import { Link, useParams } from "react-router-dom";
import { customersApi, networkApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Stat } from "@/components/ui/Stat";
import { Button } from "@/components/ui/Button";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { ScoreRing } from "@/components/domain/ScoreRing";
import { TrustBadge } from "@/components/domain/Badges";
import { PatternsCard, RelatedAccountsCard, TimelineCard } from "@/components/domain/CaseEvidence";
import { formatINR } from "@/lib/format";
import { useAuth } from "@/context/AuthContext";

export default function CustomerDetailPage() {
  const { customerId = "" } = useParams();
  const { can } = useAuth();
  const profile = useAsync(() => customersApi.getCustomer(customerId), [customerId]);
  const timeline = useAsync(() => customersApi.getCustomerTimeline(customerId), [customerId]);
  const patterns = useAsync(() => customersApi.getPatterns(customerId), [customerId], can("intel:read"));
  const related = useAsync(() => networkApi.getRelatedAccounts(customerId), [customerId], can("intel:read"));

  if (profile.loading) return <Card><CardSkeleton /></Card>;
  if (profile.error || !profile.data) {
    const nf = profile.error?.toLowerCase().includes("not found");
    return <Card>{nf ? <EmptyState title="Customer not found" message={`No scored returns for ${customerId}.`} action={<Link to="/customers"><Button variant="secondary">Back to customers</Button></Link>} /> : <ErrorState message={profile.error ?? "Unknown error"} onRetry={profile.reload} />}</Card>;
  }
  const p = profile.data;
  return (
    <>
      <PageHeader title={`Customer ${p.customer_id}`} subtitle={p.data_scope_note} actions={<TrustBadge state={p.risk_state} />} />
      <div className="space-y-4">
        <div className="grid gap-4 lg:grid-cols-[auto_1fr]">
          <Card><CardBody className="flex flex-col items-center gap-2"><ScoreRing value={p.trust_score} label="Trust" invert size={140} />
            <p className="max-w-[12rem] text-center text-xs text-muted">Higher is better. Falls with high risk scores and confirmed abuse.</p></CardBody></Card>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Returns observed" value={p.total_returns_observed} hint={`${p.returns_last_7d} in 7d · ${p.returns_last_30d} in 30d · ${p.returns_last_90d} in 90d`} />
            <Stat label="Average risk" value={p.avg_risk_score.toFixed(1)} tone="accent" hint={`Avg order ${formatINR(p.avg_order_value)}`} />
            <Stat label="Confirmed abuse" value={p.confirmed_abuse_count} tone="red" hint={`${p.legitimate_confirmed_count} confirmed legitimate`} />
            <Stat label="Suspicious reasons" value={p.suspicious_return_reason_count} tone="amber" hint={`${p.high_value_return_count} high-value returns · ${p.false_positive_count} false positives`} />
          </div>
        </div>
        {timeline.error ? <Card><ErrorState message={timeline.error} onRetry={timeline.reload} /></Card> : timeline.data && <TimelineCard rows={timeline.data.timeline} />}
        {can("intel:read") && (
          <div className="grid gap-4 lg:grid-cols-2">
            {patterns.error ? <Card><ErrorState message={patterns.error} onRetry={patterns.reload} /></Card> : patterns.data ? <PatternsCard patterns={patterns.data.patterns} /> : <Card><CardSkeleton height="h-32" /></Card>}
            {related.error ? <Card><ErrorState message={related.error} onRetry={related.reload} /></Card> : related.data ? <RelatedAccountsCard data={related.data} /> : <Card><CardSkeleton height="h-32" /></Card>}
          </div>)}
        <Card><CardHeader title="Recent cases" /><CardBody>
          {timeline.data?.timeline.filter((t) => t.case_id).slice(0, 5).map((t) => <Link key={t.case_id} to={`/cases/${t.case_id}`} className="mr-3 inline-block font-mono text-xs text-brand-700 hover:underline">{t.case_id}</Link>)}
          {!timeline.data?.timeline.some((t) => t.case_id) && <p className="text-sm text-muted">No cases.</p>}
        </CardBody></Card>
      </div>
    </>
  );
}
