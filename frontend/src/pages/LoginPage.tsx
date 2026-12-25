import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ShieldCheck } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { Button } from "@/components/ui/Button";
import { Field, Input } from "@/components/ui/Form";
import { emailRule } from "@/lib/validation";
import { errorMessage } from "@/lib/errors";

const schema = z.object({ email: emailRule, password: z.string().min(1, "Enter your password") });
type Values = z.infer<typeof schema>;

const SHOW_DEMO = import.meta.env.VITE_SHOW_DEMO_CREDENTIALS !== "false";
const DEMO = [
  { role: "Admin", email: "admin@returntrust.ai" },
  { role: "Risk Analyst", email: "analyst@returntrust.ai" },
  { role: "Reviewer", email: "reviewer@returntrust.ai" },
];

export default function LoginPage() {
  const { user, signIn, sessionExpired } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const toast = useToast();
  const [serverError, setServerError] = useState<string | null>(null);
  const { register, handleSubmit, setValue, formState: { errors, isSubmitting } } = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });

  const from = (location.state as { from?: string } | null)?.from ?? "/";
  if (user) return <Navigate to={from} replace />;

  const submit = handleSubmit(async (v) => {
    setServerError(null);
    try {
      const me = await signIn(v.email, v.password);
      toast.success(`Welcome back, ${me.full_name.split(" ")[0]}`);
      navigate(from, { replace: true });
    } catch (e) { setServerError(errorMessage(e)); }
  });

  return (
    <div className="grid min-h-full lg:grid-cols-[1.05fr_1fr]">
      <div className="hidden flex-col justify-between bg-navy-900 p-12 text-white lg:flex">
        <div className="flex items-center gap-3"><span className="grid h-10 w-10 place-items-center rounded-xl bg-white/10"><ShieldCheck className="h-6 w-6" /></span><span className="text-lg font-semibold">ReturnTrust AI</span></div>
        <div>
          <h1 className="max-w-md text-3xl font-semibold leading-tight">Catch return abuse without punishing honest customers.</h1>
          <ul className="mt-6 max-w-md space-y-3 text-sm text-white/80">
            <li>• XGBoost risk scoring with SHAP explanations for every decision</li>
            <li>• Human review queue, case investigation and full audit trail</li>
            <li>• Policy and what-if simulators to test changes before they ship</li>
          </ul>
        </div>
        <p className="text-xs text-white/50">Built for the Razorpay AI Buildathon · Track 2 · Synthetic data only</p>
      </div>

      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <h2 className="text-2xl font-semibold text-navy-900">Sign in</h2>
          <p className="mt-1 text-sm text-muted">Use your ReturnTrust account.</p>
          {sessionExpired && <p role="status" className="mt-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-800">Your session ended. Please sign in again.</p>}
          <form onSubmit={submit} className="mt-6 space-y-4" noValidate>
            <Field label="Email" htmlFor="email" error={errors.email?.message}><Input id="email" type="email" autoComplete="username" invalid={!!errors.email} {...register("email")} /></Field>
            <Field label="Password" htmlFor="password" error={errors.password?.message}><Input id="password" type="password" autoComplete="current-password" invalid={!!errors.password} {...register("password")} /></Field>
            {serverError && <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">{serverError}</p>}
            <Button type="submit" className="w-full" loading={isSubmitting}>Sign in</Button>
          </form>
          {SHOW_DEMO && (
            <div className="mt-8 rounded-xl border border-line bg-white p-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-muted">Demo accounts</p>
              <p className="mt-1 text-xs text-faint">Click to fill the email. Default password is in the README.</p>
              <div className="mt-3 flex flex-wrap gap-2">
                {DEMO.map((d) => <button key={d.email} type="button" onClick={() => setValue("email", d.email)} className="rounded-full border border-line px-3 py-1 text-xs font-medium text-brand-700 hover:bg-brand-50">{d.role}</button>)}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
