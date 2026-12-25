import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { casesApi } from "@/api";
import { useToast } from "@/context/ToastContext";
import { Button } from "@/components/ui/Button";
import { Field, Select, Textarea } from "@/components/ui/Form";
import { REVIEWER_DECISIONS } from "@/lib/risk";
import { errorMessage } from "@/lib/errors";
import type { ReviewerDecision } from "@/types/api";

const schema = z.object({
  reviewer_decision: z.enum(REVIEWER_DECISIONS.map((d) => d.value) as [string, ...string[]], { error: "Choose a decision" }),
  reviewer_notes: z.string().max(2000, "Max 2000 characters").optional(),
});
type Values = z.infer<typeof schema>;

/** Records the reviewer's decision. The server takes the reviewer's identity from the login token. */
export function ReviewPanel({ caseId, onDone }: { caseId: string; onDone: () => void }) {
  const toast = useToast();
  const [error, setError] = useState<string | null>(null);
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { reviewer_decision: "" as never, reviewer_notes: "" } });
  const chosen = REVIEWER_DECISIONS.find((d) => d.value === watch("reviewer_decision"));

  const submit = handleSubmit(async (v) => {
    setError(null);
    try {
      const r = await casesApi.submitReview(caseId, v.reviewer_decision as ReviewerDecision, v.reviewer_notes);
      toast.success("Decision recorded", r.new_status === "RESOLVED" ? "The case is resolved." : "The case stays open for follow-up.");
      onDone();
    } catch (e) { setError(errorMessage(e)); }
  });

  return (
    <form onSubmit={submit} className="space-y-4" noValidate>
      <Field label="Your decision" htmlFor="rv-decision" error={errors.reviewer_decision?.message} hint={chosen?.hint}>
        <Select id="rv-decision" invalid={!!errors.reviewer_decision} {...register("reviewer_decision")}>
          <option value="">Select…</option>{REVIEWER_DECISIONS.map((d) => <option key={d.value} value={d.value}>{d.label}</option>)}
        </Select>
      </Field>
      <Field label="Notes (optional)" htmlFor="rv-notes" error={errors.reviewer_notes?.message}><Textarea id="rv-notes" placeholder="What evidence did you rely on?" {...register("reviewer_notes")} /></Field>
      {error && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      <Button type="submit" loading={isSubmitting}>Record decision</Button>
    </form>
  );
}
