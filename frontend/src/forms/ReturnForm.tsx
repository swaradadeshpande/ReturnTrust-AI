import { useEffect } from "react";
import { useForm, type FieldErrors, type UseFormRegister } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { Button } from "@/components/ui/Button";
import { Field, Input, Select } from "@/components/ui/Form";
import { CITIES, CITY_TIERS, PAYMENT_MODES, PRODUCT_CATEGORIES, RETURN_REASONS } from "@/lib/constants";
import { EMPTY_RETURN, returnSchema, type ReturnFormValues } from "./returnSchema";

interface Props {
  defaultValues?: Partial<ReturnFormValues>;
  /** Changing this key replaces the form contents (used by "Load sample"). */
  resetKey?: number | string;
  onSubmit: (v: ReturnFormValues) => void | Promise<void>;
  submitLabel: string;
  submitting?: boolean;
  showIds?: boolean;
  /** Called on every change with the latest *valid-or-not* raw values (what-if uses this to track edits). */
  onChange?: (v: Partial<ReturnFormValues>) => void;
  extraActions?: React.ReactNode;
}

const group = "grid gap-4 sm:grid-cols-2 lg:grid-cols-3";
const Section = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <fieldset className="rounded-xl border border-line p-4"><legend className="px-2 text-xs font-semibold uppercase tracking-wide text-muted">{title}</legend><div className={group}>{children}</div></fieldset>
);

function NumField({ name, label, step, hint, register, errors }: { name: keyof ReturnFormValues; label: string; step?: string; hint?: string; register: UseFormRegister<ReturnFormValues>; errors: FieldErrors<ReturnFormValues> }) {
  return (
    <Field label={label} htmlFor={name} hint={hint} error={errors[name]?.message as string | undefined}>
      <Input id={name} type="number" inputMode="decimal" step={step ?? "any"} invalid={!!errors[name]} {...register(name, { valueAsNumber: true })} />
    </Field>
  );
}
function SelField({ name, label, options, register, errors }: { name: keyof ReturnFormValues; label: string; options: string[]; register: UseFormRegister<ReturnFormValues>; errors: FieldErrors<ReturnFormValues> }) {
  return (
    <Field label={label} htmlFor={name} error={errors[name]?.message as string | undefined}>
      <Select id={name} invalid={!!errors[name]} {...register(name)}>{options.map((o) => <option key={o} value={o}>{o}</option>)}</Select>
    </Field>
  );
}

export function ReturnForm({ defaultValues, resetKey, onSubmit, submitLabel, submitting, showIds = true, onChange, extraActions }: Props) {
  const { register, handleSubmit, reset, watch, formState: { errors } } = useForm<ReturnFormValues>({
    resolver: zodResolver(returnSchema), defaultValues: { ...EMPTY_RETURN, ...defaultValues } as ReturnFormValues,
  });
  useEffect(() => { if (defaultValues) reset({ ...EMPTY_RETURN, ...defaultValues } as ReturnFormValues); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [resetKey]);
  useEffect(() => { if (!onChange) return; const sub = watch((v) => onChange(v as Partial<ReturnFormValues>)); return () => sub.unsubscribe(); }, [watch, onChange]);

  const p = { register, errors };
  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
      {showIds && (
        <Section title="Identity (optional)">
          <Field label="Customer ID" htmlFor="customer_id" hint="Leave blank to create a new customer." error={errors.customer_id?.message}><Input id="customer_id" placeholder="e.g. CUST-00123" {...register("customer_id")} /></Field>
          <Field label="Device ID" htmlFor="device_id" hint="Accounts sharing a device show up in Network Intelligence." error={errors.device_id?.message}><Input id="device_id" placeholder="e.g. DEV-0042" {...register("device_id")} /></Field>
        </Section>
      )}
      <Section title="Order">
        <SelField name="product_category" label="Product category" options={PRODUCT_CATEGORIES} {...p} />
        <NumField name="order_value" label="Order value (₹)" {...p} />
        <SelField name="payment_mode" label="Payment mode" options={PAYMENT_MODES} {...p} />
        <SelField name="city" label="City" options={CITIES} {...p} />
        <SelField name="city_tier" label="City tier" options={CITY_TIERS} {...p} />
        <Field label="Pincode" htmlFor="pincode" error={errors.pincode?.message}><Input id="pincode" invalid={!!errors.pincode} {...register("pincode")} /></Field>
      </Section>
      <Section title="Return">
        <SelField name="return_reason" label="Return reason" options={RETURN_REASONS} {...p} />
        <NumField name="days_to_return" label="Days since delivery" step="1" {...p} />
      </Section>
      <Section title="Customer & behaviour signals">
        <NumField name="account_age_days" label="Account age (days)" step="1" {...p} />
        <NumField name="device_id_user_count" label="Accounts on this device" step="1" {...p} />
        <NumField name="return_ratio_30d" label="Return ratio, last 30 days" step="0.01" hint="0 to 1" {...p} />
        <NumField name="cod_to_prepaid_ratio" label="COD-to-prepaid ratio" step="0.01" hint="0 to 1" {...p} />
        <NumField name="category_risk_score" label="Category risk score" step="0.01" hint="0 to 1" {...p} />
        <NumField name="zip_code_fraud_rate" label="Pincode fraud rate" step="0.001" hint="0 to 1" {...p} />
      </Section>
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" loading={submitting}>{submitLabel}</Button>
        {extraActions}
      </div>
    </form>
  );
}
