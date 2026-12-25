import { CATEGORY_COLOR } from "@/lib/risk";
import type { Decomposition } from "@/types/api";

/** The four risk groups as a stacked bar plus a legend. Values are the backend's group shares of risk. */
export function DecompositionBars({ data }: { data: Decomposition }) {
  const entries = Object.entries(data) as [keyof Decomposition, number][];
  const total = entries.reduce((s, [, v]) => s + Math.max(0, v), 0) || 1;
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full bg-canvas" role="img" aria-label="Risk decomposition by group">
        {entries.map(([k, v]) => <div key={k} style={{ width: `${(Math.max(0, v) / total) * 100}%`, background: CATEGORY_COLOR[k] }} title={`${k}: ${v}`} />)}
      </div>
      <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
        {entries.map(([k, v]) => (
          <div key={k} className="flex items-center justify-between rounded-lg bg-canvas px-3 py-2">
            <dt className="flex items-center gap-2 capitalize text-muted"><span className="h-2.5 w-2.5 rounded-full" style={{ background: CATEGORY_COLOR[k] }} />{k}</dt>
            <dd className="font-semibold text-ink">{Number(v).toFixed(1)}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
