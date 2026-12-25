import { CATEGORY_COLOR } from "@/lib/risk";
import { cn } from "@/lib/cn";

interface Driver { feature: string; value: number | string; shap_contribution: number; category: string }

/**
 * Diverging SHAP bar chart. Right/red = pushes the risk UP, left/teal = pushes it DOWN.
 * Units are the model's log-odds contribution, so bars are comparable but are not percentage points.
 */
export function ShapBars({ drivers }: { drivers: Driver[] }) {
  const max = Math.max(0.0001, ...drivers.map((d) => Math.abs(d.shap_contribution)));
  return (
    <ul className="space-y-3" aria-label="SHAP feature contributions">
      {drivers.map((d) => {
        const pct = (Math.abs(d.shap_contribution) / max) * 100;
        const up = d.shap_contribution >= 0;
        return (
          <li key={d.feature} className="grid grid-cols-[minmax(0,9rem)_1fr_3.5rem] items-center gap-3 sm:grid-cols-[minmax(0,12rem)_1fr_4rem]">
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-ink" title={d.feature}>{d.feature}</p>
              <p className="truncate text-xs text-muted">
                <span className="mr-1 inline-block h-2 w-2 rounded-full align-middle" style={{ background: CATEGORY_COLOR[d.category] ?? "#8a96b0" }} />
                {d.category} · value {typeof d.value === "number" ? Number(d.value.toFixed(2)) : d.value}
              </p>
            </div>
            <div className="relative h-5">
              <div className="absolute inset-y-0 left-1/2 w-px bg-line" />
              <div className={cn("absolute inset-y-0.5 rounded-sm", up ? "left-1/2 bg-risk-crit/80" : "right-1/2 bg-teal-500/80")}
                style={{ width: `${pct / 2}%` }} />
            </div>
            <span className={cn("text-right font-mono text-xs", up ? "text-risk-crit" : "text-teal-600")}>
              {up ? "+" : "−"}{Math.abs(d.shap_contribution).toFixed(2)}
            </span>
          </li>
        );
      })}
      <li className="flex justify-between pt-1 text-[11px] text-faint"><span>← lowers risk</span><span>raises risk →</span></li>
    </ul>
  );
}
