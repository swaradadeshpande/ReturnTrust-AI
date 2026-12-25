import { useState } from "react";
import { ArrowDown, ArrowRight, ArrowUp, Sparkles } from "lucide-react";
import { returnsApi, simulatorApi } from "@/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ReturnForm } from "@/forms/ReturnForm";
import { fromPayload, toPayload, type ReturnFormValues } from "@/forms/returnSchema";
import { ScoreResultView } from "@/components/domain/ScoreResultView";
import { DecisionBadge } from "@/components/domain/Badges";
import { ScoreRing } from "@/components/domain/ScoreRing";
import { errorMessage } from "@/lib/errors";
import type { ScoreResult } from "@/types/api";

/** Score a hypothetical return — first run becomes the baseline, later runs show the change. Nothing is saved. */
export default function WhatIfPage() {
  const { can } = useAuth();
  const toast = useToast();
  const [initial, setInitial] = useState<Partial<ReturnFormValues> | undefined>();
  const [resetKey, setResetKey] = useState(0);
  const [baseline, setBaseline] = useState<ScoreResult | null>(null);
  const [current, setCurrent] = useState<ScoreResult | null>(null);
  const [busy, setBusy] = useState(false);

  const loadSample = async (kind: "abuse" | "legit") => {
    try { setInitial(fromPayload(await returnsApi.getSampleReturn(kind))); setResetKey((k) => k + 1); setBaseline(null); setCurrent(null); toast.info("Sample loaded", "Run it to set the baseline, then change values."); }
    catch (e) { toast.error("Couldn't load a sample", errorMessage(e)); }
  };
  const run = async (v: ReturnFormValues) => {
    setBusy(true);
    try {
      const r = await simulatorApi.whatIf(toPayload(v, false));
      if (!baseline) setBaseline(r);
      setCurrent(r);
    } catch (e) { toast.error("Simulation failed", errorMessage(e)); } finally { setBusy(false); }
  };

  const delta = baseline && current ? current.risk_score - baseline.risk_score : 0;
  return (
    <>
      <PageHeader title="What-if simulator" subtitle="Change one signal at a time and see how the risk score and decision respond. Nothing is saved." />
      <div className="space-y-6">
        <Card>
          <CardHeader title="Scenario" action={<div className="flex flex-wrap gap-2">
            {can("demo:use") && <><Button size="sm" variant="secondary" onClick={() => loadSample("abuse")}><Sparkles className="h-4 w-4" />Sample: suspicious</Button><Button size="sm" variant="secondary" onClick={() => loadSample("legit")}>Sample: genuine</Button></>}
            {baseline && <Button size="sm" variant="ghost" onClick={() => { setBaseline(current); }}>Use current as baseline</Button>}
          </div>} />
          <CardBody><ReturnForm showIds={false} defaultValues={initial} resetKey={resetKey} onSubmit={run} submitting={busy} submitLabel={baseline ? "Re-run with changes" : "Run baseline"} /></CardBody>
        </Card>

        {baseline && current && baseline !== current && (
          <Card><CardHeader title="Baseline vs current" /><CardBody>
            <div className="flex flex-wrap items-center justify-center gap-6 sm:gap-10">
              <div className="space-y-2 text-center"><p className="text-xs font-medium uppercase text-muted">Baseline</p><ScoreRing value={baseline.risk_score} label="Risk" /><DecisionBadge decision={baseline.decision} /></div>
              <div className="text-center"><ArrowRight className="mx-auto h-6 w-6 text-faint" />
                <p data-testid="delta" className={`mt-1 inline-flex items-center gap-1 text-lg font-semibold ${delta > 0 ? "text-risk-crit" : delta < 0 ? "text-teal-600" : "text-muted"}`}>
                  {delta > 0 ? <ArrowUp className="h-4 w-4" /> : delta < 0 ? <ArrowDown className="h-4 w-4" /> : null}{delta > 0 ? "+" : ""}{delta.toFixed(1)} pts</p>
                {baseline.decision !== current.decision && <p className="mt-1 text-xs font-medium text-brand-700">Decision changed</p>}</div>
              <div className="space-y-2 text-center"><p className="text-xs font-medium uppercase text-muted">Current</p><ScoreRing value={current.risk_score} label="Risk" /><DecisionBadge decision={current.decision} /></div>
            </div></CardBody></Card>
        )}
        {current && <ScoreResultView result={current} />}
      </div>
    </>
  );
}
