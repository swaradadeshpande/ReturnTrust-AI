import { useState } from "react";
import { LineChart as SweepIcon } from "lucide-react";
import { simulatorApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useDebounce } from "@/hooks/useDebounce";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { Stat } from "@/components/ui/Stat";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/States";
import { SweepChart } from "@/charts/Charts";
import { formatINR, formatNumber, formatPct } from "@/lib/format";
import { errorMessage } from "@/lib/errors";

const THRESHOLDS = [0.05, 0.08, 0.1, 0.12, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5];

/** Replays the fixed held-out test set under a different flag threshold and cost assumptions. */
export default function PolicyPage() {
  const toast = useToast();
  const [threshold, setThreshold] = useState(0.12);
  const [ltv, setLtv] = useState("");
  const [review, setReview] = useState("");
  const [sweep, setSweep] = useState<{ threshold: number; net: number; precision: number; recall: number }[] | null>(null);
  const [sweeping, setSweeping] = useState(false);

  const params = useDebounce({ threshold, ltv, review }, 300);
  const cost = { customer_ltv_loss: params.ltv === "" ? undefined : Number(params.ltv), manual_review_cost: params.review === "" ? undefined : Number(params.review) };
  const sim = useAsync(() => simulatorApi.simulatePolicy({ threshold: params.threshold, ...cost }), [params.threshold, params.ltv, params.review]);

  const runSweep = async () => {
    setSweeping(true);
    try {
      const results = await Promise.all(THRESHOLDS.map((t) => simulatorApi.simulatePolicy({ threshold: t, ...cost })));
      setSweep(results.map((r, i) => ({ threshold: THRESHOLDS[i], net: r.financial_impact.net_impact, precision: r.standard_metrics.precision, recall: r.standard_metrics.recall })));
    } catch (e) { toast.error("Sweep failed", errorMessage(e)); } finally { setSweeping(false); }
  };

  const d = sim.data;
  const best = sweep?.reduce((a, b) => (b.net > a.net ? b : a));
  return (
    <>
      <PageHeader title="Policy simulator" subtitle="Test a different flagging threshold or cost assumptions on the same held-out test set. This re-scores existing predictions — it does not retrain the model." />
      <div className="grid gap-4 lg:grid-cols-[22rem_1fr]">
        <Card><CardHeader title="Assumptions" /><CardBody className="space-y-5">
          <div>
            <div className="mb-1 flex justify-between text-xs font-medium text-muted"><label htmlFor="thr">Flag threshold</label><span className="font-mono text-ink">{threshold.toFixed(2)}</span></div>
            <input id="thr" type="range" min={0.01} max={0.9} step={0.01} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} className="w-full accent-brand-600" />
            <p className="mt-1 text-xs text-faint">Returns scoring above this are flagged for action. Lower = catch more, but more false alarms.</p>
          </div>
          <Field label="Customer lifetime-value loss per false flag (₹)" htmlFor="ltv" hint="Leave blank for the default."><Input id="ltv" type="number" min={0} value={ltv} onChange={(e) => setLtv(e.target.value)} /></Field>
          <Field label="Manual review cost per false alarm (₹)" htmlFor="rev" hint="Leave blank for the default."><Input id="rev" type="number" min={0} value={review} onChange={(e) => setReview(e.target.value)} /></Field>
          <Button variant="secondary" className="w-full" onClick={() => { setThreshold(0.12); setLtv(""); setReview(""); }}>Reset to defaults</Button>
        </CardBody></Card>

        <div className="space-y-4">
          {sim.error ? <Card><ErrorState message={sim.error} onRetry={sim.reload} /></Card> : !d ? <Card><CardSkeleton /></Card> : (
            <div className={sim.loading ? "space-y-4 opacity-60 transition-opacity" : "space-y-4"}>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                <Stat label="Net impact" value={formatINR(d.financial_impact.net_impact)} tone={d.financial_impact.net_impact >= 0 ? "teal" : "red"} hint="Fraud prevented minus all costs" />
                <Stat label="Precision" value={formatPct(d.standard_metrics.precision)} hint="Of flagged, share truly abusive" />
                <Stat label="Recall" value={formatPct(d.standard_metrics.recall)} tone="accent" hint="Of abusive, share caught" />
                <Stat label="F1" value={formatPct(d.standard_metrics.f1)} tone="amber" />
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <Card><CardHeader title="Confusion matrix" subtitle="Held-out test set" /><CardBody>
                  <div className="grid grid-cols-2 gap-2 text-center text-sm">
                    <div className="rounded-lg bg-teal-50 p-4"><p className="text-xs text-muted">Caught abuse (TP)</p><p className="text-2xl font-semibold text-teal-600">{formatNumber(d.confusion_matrix.TP)}</p></div>
                    <div className="rounded-lg bg-amber-50 p-4"><p className="text-xs text-muted">False alarms (FP)</p><p className="text-2xl font-semibold text-amber-700">{formatNumber(d.confusion_matrix.FP)}</p></div>
                    <div className="rounded-lg bg-red-50 p-4"><p className="text-xs text-muted">Missed abuse (FN)</p><p className="text-2xl font-semibold text-risk-crit">{formatNumber(d.confusion_matrix.FN)}</p></div>
                    <div className="rounded-lg bg-canvas p-4"><p className="text-xs text-muted">Correctly passed (TN)</p><p className="text-2xl font-semibold text-ink">{formatNumber(d.confusion_matrix.TN)}</p></div>
                  </div></CardBody></Card>
                <Card><CardHeader title="Financial impact" /><CardBody>
                  <dl className="space-y-2 text-sm">
                    {([["Fraud loss prevented", d.financial_impact.fraud_loss_prevented, "text-teal-600"], ["Manual review cost", -d.financial_impact.manual_review_cost, "text-risk-crit"],
                      ["False-positive friction cost", -d.financial_impact.false_positive_cost, "text-risk-crit"], ["Missed-fraud loss", -d.financial_impact.false_negative_loss, "text-risk-crit"]] as const).map(([k, v, c]) => (
                      <div key={k} className="flex justify-between"><dt className="text-muted">{k}</dt><dd className={`font-mono ${c}`}>{formatINR(v)}</dd></div>))}
                    <div className="flex justify-between border-t border-line pt-2 font-semibold"><dt>Net impact</dt><dd className="font-mono">{formatINR(d.financial_impact.net_impact)}</dd></div>
                  </dl></CardBody></Card>
              </div>
              <p className="text-xs text-muted">{d.mode}</p>
            </div>)}

          <Card><CardHeader title="Threshold sweep" subtitle="Net impact across ten thresholds with your cost assumptions" action={<Button size="sm" variant="secondary" onClick={runSweep} loading={sweeping}><SweepIcon className="h-4 w-4" />Run sweep</Button>} />
            <CardBody>{sweep ? <><SweepChart data={sweep} /><p className="mt-2 text-sm text-muted">Best of the tested thresholds: <span className="font-semibold text-ink">{best!.threshold}</span> (net {formatINR(best!.net)}). Tuned on the same test set, so treat it as indicative.</p></> : <p className="text-sm text-muted">Click “Run sweep” to compare thresholds side by side.</p>}</CardBody></Card>
        </div>
      </div>
    </>
  );
}
