import { useState } from "react";
import { casesApi } from "@/api";
import { useToast } from "@/context/ToastContext";
import { Button } from "@/components/ui/Button";
import { Select } from "@/components/ui/Form";
import { errorMessage } from "@/lib/errors";
import type { Outcome } from "@/types/api";

/** Ground-truth label (what really happened) — feeds the model-vs-human comparison on the monitoring page. */
export function FeedbackPanel({ caseId, onDone }: { caseId: string; onDone: () => void }) {
  const toast = useToast();
  const [outcome, setOutcome] = useState<Outcome | "">("");
  const [busy, setBusy] = useState(false);
  const save = async () => {
    if (!outcome) return;
    setBusy(true);
    try { await casesApi.submitFeedback(caseId, outcome); toast.success("Outcome saved"); onDone(); }
    catch (e) { toast.error("Couldn't save the outcome", errorMessage(e)); }
    finally { setBusy(false); }
  };
  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select aria-label="Actual outcome" className="w-56" value={outcome} onChange={(e) => setOutcome(e.target.value as Outcome | "")}>
        <option value="">Actual outcome…</option><option value="LEGITIMATE">Legitimate</option><option value="CONFIRMED_ABUSE">Confirmed abuse</option><option value="UNCERTAIN">Uncertain</option>
      </Select>
      <Button variant="secondary" onClick={save} loading={busy} disabled={!outcome}>Save outcome</Button>
    </div>
  );
}
