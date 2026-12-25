import { Activity, AlertTriangle, CheckCircle2 } from "lucide-react";
import { analyticsApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/context/AuthContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Stat } from "@/components/ui/Stat";
import { Badge } from "@/components/ui/Badge";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { CalibrationChart, DistributionChart } from "@/charts/Charts";
import { formatDate, formatINR, formatPct } from "@/lib/format";

export default function MonitoringPage() {
  const { can } = useAuth();
  const advanced = can("analytics:advanced");
  const info = useAsync(analyticsApi.getModelInfo, []);
  const mon = useAsync(analyticsApi.getMonitoring, [], advanced);
  const cal = useAsync(analyticsApi.getCalibration, [], advanced);
  const fin = useAsync(analyticsApi.getFinancial, [], advanced);

  const drift = mon.data?.status === "POTENTIAL_DRIFT";
  return (
    <>
      <PageHeader title="Model monitoring" subtitle="Is the model still seeing the kind of data it was trained on, and is it well calibrated? Based on synthetic data." />
      <div className="space-y-4">
        {info.error ? <Card><ErrorState message={info.error} onRetry={info.reload} /></Card> : !info.data ? <Card><CardSkeleton height="h-24" /></Card> : (
          <Card><CardHeader title="Deployed model" action={<Badge tone="teal"><CheckCircle2 className="h-3.5 w-3.5" />Active</Badge>} /><CardBody>
            <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-5">
              <div><dt className="text-xs text-muted">Version</dt><dd className="font-mono font-medium">{info.data.current_version}</dd></div>
              <div><dt className="text-xs text-muted">Dataset</dt><dd className="font-medium">{info.data.dataset_version}</dd></div>
              <div><dt className="text-xs text-muted">Feature schema</dt><dd className="font-medium">{info.data.feature_schema_version} · {info.data.n_features} features</dd></div>
              <div><dt className="text-xs text-muted">Flag threshold</dt><dd className="font-medium">{info.data.flag_threshold}</dd></div>
              <div><dt className="text-xs text-muted">Avg item value</dt><dd className="font-medium">{formatINR(info.data.avg_return_item_value)}</dd></div>
            </dl>
            <TableWrap className="mt-4"><THead><tr><Th>Registered version</Th><Th>Trained</Th><Th>Dataset</Th><Th>Threshold</Th><Th>Registered</Th></tr></THead>
              <tbody>{info.data.registered_versions.map((v) => <Tr key={v.version}><Td className="font-mono text-xs">{v.version}</Td><Td>{v.training_date}</Td><Td>{v.dataset_version}</Td><Td>{v.threshold}</Td><Td>{formatDate(v.registered_at)}</Td></Tr>)}</tbody></TableWrap>
          </CardBody></Card>)}

        {!advanced ? <Card><EmptyState icon={Activity} title="Drift and calibration need analyst access" message="Your role can see the deployed model, but not drift or calibration reports." /></Card> : (
          <>
            {mon.error ? <Card><ErrorState message={mon.error} onRetry={mon.reload} /></Card> : !mon.data ? <Card><CardSkeleton /></Card> : (
              <Card>
                <CardHeader title="Score drift" subtitle="Live score distribution vs. the held-out reference set" action={mon.data.status === "INSUFFICIENT_DATA" ? <Badge>Not enough data</Badge> : <Badge tone={drift ? "amber" : "teal"}>{drift ? <AlertTriangle className="h-3.5 w-3.5" /> : <CheckCircle2 className="h-3.5 w-3.5" />}{drift ? "Potential drift" : "Stable"}</Badge>} />
                <CardBody className="space-y-4">
                  <p className="text-sm text-ink">{mon.data.flag}</p>
                  <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <Stat label="Live returns scored" value={mon.data.n_live} />
                    <Stat label="PSI" value={mon.data.psi != null ? mon.data.psi.toFixed(3) : "—"} tone="accent" hint="<0.1 stable · >0.25 significant shift" />
                    <Stat label="Avg score: live vs ref" value={mon.data.avg_score_live != null ? `${mon.data.avg_score_live.toFixed(1)} / ${mon.data.avg_score_reference?.toFixed(1)}` : "—"} tone="teal" />
                    <Stat label="High-risk %: live vs ref" value={mon.data.high_risk_pct_live != null ? `${mon.data.high_risk_pct_live.toFixed(1)}% / ${mon.data.high_risk_pct_reference?.toFixed(1)}%` : "—"} tone="amber" />
                  </div>
                  {mon.data.distribution && <DistributionChart data={mon.data.distribution} />}
                  {mon.data.limitation && <p className="text-xs text-muted">{mon.data.limitation}</p>}
                </CardBody>
              </Card>)}

            <div className="grid gap-4 lg:grid-cols-2">
              {cal.error ? <Card><ErrorState message={cal.error} onRetry={cal.reload} /></Card> : !cal.data ? <Card><CardSkeleton /></Card> : (
                <Card><CardHeader title="Calibration" subtitle={`Brier score ${cal.data.calibration.brier_score}`} /><CardBody className="space-y-3">
                  <CalibrationChart data={cal.data.calibration.calibration_curve} />
                  <p className="text-sm">{cal.data.calibration.interpretation}</p><p className="text-xs text-muted">{cal.data.calibration.caveat}</p>
                  <p className="rounded-lg bg-canvas p-3 text-xs text-muted">Model vs human outcomes: {cal.data.model_vs_human_outcomes.note} (reviewed: {cal.data.model_vs_human_outcomes.n_reviewed})</p></CardBody></Card>)}
              {fin.error ? <Card><ErrorState message={fin.error} onRetry={fin.reload} /></Card> : !fin.data ? <Card><CardSkeleton /></Card> : (
                <Card><CardHeader title="ML vs rule baseline" subtitle={`Held-out test set (${fin.data.split.test} returns, threshold ${fin.data.flag_threshold})`} />
                  <TableWrap><THead><tr><Th>Metric</Th><Th className="text-right">XGBoost</Th><Th className="text-right">Rule baseline</Th></tr></THead><tbody>
                    <Tr><Td>Precision</Td><Td className="text-right">{formatPct(fin.data.ml.precision)}</Td><Td className="text-right">{formatPct(fin.data.rule_baseline.precision)}</Td></Tr>
                    <Tr><Td>Recall</Td><Td className="text-right">{formatPct(fin.data.ml.recall)}</Td><Td className="text-right">{formatPct(fin.data.rule_baseline.recall)}</Td></Tr>
                    <Tr><Td>F1</Td><Td className="text-right">{formatPct(fin.data.ml.f1)}</Td><Td className="text-right">{formatPct(fin.data.rule_baseline.f1)}</Td></Tr>
                    <Tr><Td>Fraud loss saved</Td><Td className="text-right">{formatINR(fin.data.ml.fraud_loss_saved)}</Td><Td className="text-right">{formatINR(fin.data.rule_baseline.fraud_loss_saved)}</Td></Tr>
                    <Tr className="font-semibold"><Td>Net margin saved</Td><Td className="text-right">{formatINR(fin.data.ml.net_margin_saved)}</Td><Td className="text-right">{formatINR(fin.data.rule_baseline.net_margin_saved)}</Td></Tr>
                  </tbody></TableWrap>
                  <p className="px-5 py-3 text-xs text-muted">Synthetic data. Costs assume ₹{fin.data.assumptions.customer_ltv_loss} lifetime-value loss per false flag and ₹{fin.data.assumptions.manual_review_cost} per manual review.</p></Card>)}
            </div>
          </>)}
      </div>
    </>
  );
}
