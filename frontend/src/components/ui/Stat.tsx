import type { LucideIcon } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { Card } from "./Card";

export function Stat({ label, value, hint, icon: Icon, tone = "brand" }:
  { label: string; value: ReactNode; hint?: ReactNode; icon?: LucideIcon; tone?: "brand" | "accent" | "teal" | "amber" | "red" }) {
  const t = { brand: "bg-brand-50 text-brand-600", accent: "bg-accent-50 text-accent-600", teal: "bg-teal-50 text-teal-600", amber: "bg-amber-50 text-amber-700", red: "bg-red-50 text-risk-crit" }[tone];
  return (
    <Card className="p-4">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-medium text-muted">{label}</p>
          <p className="mt-1.5 truncate text-2xl font-semibold tracking-tight text-ink">{value}</p>
          {hint && <p className="mt-1 text-xs text-faint">{hint}</p>}
        </div>
        {Icon && <div className={cn("rounded-lg p-2", t)}><Icon className="h-5 w-5" /></div>}
      </div>
    </Card>
  );
}
