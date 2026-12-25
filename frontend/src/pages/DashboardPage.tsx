import { useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, ClipboardList, IndianRupee, ShieldAlert, Undo2, UserCheck } from "lucide-react";
import { analyticsApi, returnsApi } from "@/api";
import { useToast } from "@/context/ToastContext";
import { errorMessage } from "@/lib/errors";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/context/AuthContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Stat } from "@/components/ui/Stat";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { Button } from "@/components/ui/Button";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { DecisionBadge, RiskBadge, StatusBadge } from "@/components/domain/Badges";
import { CategoryChart, DecisionDonut, ScoreHistogram, VolumeChart } from "@/charts/Charts";
import { formatINR, formatNumber, formatPct } from "@/lib/format";

export default function DashboardPage() {
  const { can } = useAuth();
  const toast = useToast();
  const [seeding, setSeeding] = useState(false);
  const ov = useAsync(analyticsApi.getOverview, []);
  const dash = useAsync(() => analyticsApi.getDashboard(30), []);

  const loading = ov.loading || dash.loading;
  const error = ov.error || dash.error;
  const reload = () => { ov.reload(); dash.reload(); };
  const seed = async () => {
    setSeeding(true);
    try { const r = await returnsApi.seedDemoData(30); toast.success("Demo data loaded", `${r.scored} synthetic returns scored.`); reload(); }
    catch (e) { toast.error("Couldn't load demo data", errorMessage(e)); } finally { setSeeding(false); }
  };

  return (
    <>
      <PageHeader title="Dashboard" subtitle="Live view of scored returns, open cases and model performance. Charts cover the last 30 days."
        actions={can("returns:score") && <Link to="/assess"><Button>Assess a return</Button></Link>} />
      {error ? <Card><ErrorState message={error} onRetry={reload} /></Card> : loading || !ov.data || !dash.data ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[0, 1, 2, 3].map((i) => <Card key={i}><CardSkeleton height="h-16" /></Card>)}</div>
          <div className="grid gap-4 lg:grid-cols-3"><Card className="lg:col-span-2"><CardSkeleton /></Card><Card><CardSkeleton /></Card></div>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Stat label="Returns scored" value={formatNumber(ov.data.total_return_requests)} icon={Undo2} hint={`Avg risk score ${ov.data.average_risk_score.toFixed(1)}`} />
            <Stat label="High-risk returns" value={formatNumber(ov.data.high_risk_returns)} icon={ShieldAlert} tone="red" hint="Cases flagged HIGH_RISK" />
            <Stat label="Awaiting human review" value={formatNumber(ov.data.returns_requiring_review)} icon={UserCheck} tone="accent" hint={`Backlog of new cases: ${ov.data.review_backlog}`} />
            <Stat label="Confirmed abuse" value={formatNumber(ov.data.confirmed_abuse_count)} icon={AlertTriangle} tone="amber" hint={`Loss prevented (live): ${formatINR(ov.data.potential_loss_prevented_live)}`} />
          </div>

          {dash.data.total_scored === 0 ? (
            <Card><EmptyState icon={ClipboardList} title="No returns scored yet" message="Assess a return, or load some synthetic demo data to see the charts." action={<div className="flex gap-2">{can("returns:score") && <Link to="/assess"><Button>Assess a return</Button></Link>}{can("demo:use") && <Button variant="secondary" loading={seeding} onClick={seed}>Load demo data</Button>}</div>} /></Card>
          ) : (
            <>
              <div className="grid gap-4 lg:grid-cols-3">
                <Card className="lg:col-span-2"><CardHeader title="Return volume" subtitle="Scored returns per day, and how many were high risk" /><CardBody><VolumeChart data={dash.data.volume_by_day} /></CardBody></Card>
                <Card><CardHeader title="Decisions" subtitle="Recommended action mix" /><CardBody><DecisionDonut data={dash.data.decision_distribution} /></CardBody></Card>
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <Card><CardHeader title="Risk score distribution" subtitle="Number of returns per score band (0–100)" /><CardBody><ScoreHistogram data={dash.data.risk_histogram} /></CardBody></Card>
                <Card><CardHeader title="By product category" subtitle="Volume and high-risk count" /><CardBody><CategoryChart data={dash.data.category_breakdown} /></CardBody></Card>
              </div>
              <Card>
                <CardHeader title="Top open cases" subtitle="Highest-risk cases not yet resolved" action={<Link to="/cases" className="text-sm font-medium text-brand-700 hover:underline">All cases</Link>} />
                {dash.data.top_open_cases.length === 0 ? <EmptyState title="No open cases" message="Everything flagged so far has been resolved." /> : (
                  <TableWrap>
                    <THead><tr><Th>Case</Th><Th>Customer</Th><Th>Item</Th><Th>Risk</Th><Th>Decision</Th><Th>Status</Th><Th>Assigned</Th></tr></THead>
                    <tbody>{dash.data.top_open_cases.map((c) => (
                      <Tr key={c.case_id} className="hover:bg-canvas/60">
                        <Td><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/cases/${c.case_id}`}>{c.case_id}</Link></Td>
                        <Td>{c.customer_id}</Td><Td>{c.product_category}<span className="block text-xs text-faint">{formatINR(c.order_value)}</span></Td>
                        <Td><RiskBadge score={c.risk_score} /></Td><Td><DecisionBadge decision={c.decision} /></Td><Td><StatusBadge status={c.status} /></Td>
                        <Td className="text-xs">{c.assigned_reviewer ?? <span className="text-faint">Unassigned</span>}</Td>
                      </Tr>))}</tbody>
                  </TableWrap>
                )}
              </Card>
            </>
          )}

          <Card>
            <CardHeader title="Model performance (held-out test set)" subtitle="Offline results on synthetic data — not live production accuracy" />
            <CardBody>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                <Stat label="Precision" value={formatPct(ov.data.official_held_out_metrics.ml.precision)} />
                <Stat label="Recall" value={formatPct(ov.data.official_held_out_metrics.ml.recall)} />
                <Stat label="ROC-AUC" value={ov.data.official_held_out_metrics.ml.roc_auc?.toFixed(3) ?? "—"} />
                <Stat label="Net margin saved (ML)" value={formatINR(ov.data.official_held_out_metrics.ml.net_margin_saved)} icon={IndianRupee} tone="teal" />
                <Stat label="Net margin (rule baseline)" value={formatINR(ov.data.official_held_out_metrics.rule_baseline.net_margin_saved)} tone="amber" />
              </div>
              <p className="mt-3 text-xs text-muted">{ov.data.false_positive_rate_note}</p>
            </CardBody>
          </Card>
        </div>
      )}
    </>
  );
}
