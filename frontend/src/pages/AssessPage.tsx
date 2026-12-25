import { useState } from "react";
import { Sparkles } from "lucide-react";
import { returnsApi } from "@/api";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { ReturnForm } from "@/forms/ReturnForm";
import { fromPayload, toPayload, type ReturnFormValues } from "@/forms/returnSchema";
import { ScoreResultView } from "@/components/domain/ScoreResultView";
import { errorMessage } from "@/lib/errors";
import type { ScoreResult } from "@/types/api";

export default function AssessPage() {
  const { can } = useAuth();
  const toast = useToast();
  const [initial, setInitial] = useState<Partial<ReturnFormValues> | undefined>();
  const [resetKey, setResetKey] = useState(0);
  const [result, setResult] = useState<ScoreResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSample = async (kind: "random" | "abuse" | "legit") => {
    try { setInitial(fromPayload(await returnsApi.getSampleReturn(kind))); setResetKey((k) => k + 1); setResult(null); toast.info("Sample loaded", "Review the values, then submit."); }
    catch (e) { toast.error("Couldn't load a sample", errorMessage(e)); }
  };

  const submit = async (v: ReturnFormValues) => {
    setBusy(true); setError(null);
    try {
      const r = await returnsApi.scoreReturn(toPayload(v));
      setResult(r);
      toast.success("Return scored", r.case_id ? `Case ${r.case_id} created.` : undefined);
    } catch (e) { setError(errorMessage(e)); toast.error("Scoring failed", errorMessage(e)); }
    finally { setBusy(false); }
  };

  return (
    <>
      <PageHeader title="Risk assessment" subtitle="Submit a return request. The backend scores it with the XGBoost model, explains it with SHAP, applies the risk policy and opens a case." />
      <div className="space-y-6">
        <Card>
          <CardHeader title="Return details" action={can("demo:use") && (
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="secondary" onClick={() => loadSample("abuse")}><Sparkles className="h-4 w-4" />Sample: suspicious</Button>
              <Button size="sm" variant="secondary" onClick={() => loadSample("legit")}>Sample: genuine</Button>
              <Button size="sm" variant="ghost" onClick={() => loadSample("random")}>Random</Button>
            </div>)} />
          <CardBody>
            <ReturnForm defaultValues={initial} resetKey={resetKey} onSubmit={submit} submitting={busy} submitLabel="Score this return" />
            {error && <p role="alert" className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          </CardBody>
        </Card>
        {result && <ScoreResultView result={result} persisted />}
      </div>
    </>
  );
}
