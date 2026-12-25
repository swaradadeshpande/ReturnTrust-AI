import { cn } from "@/lib/cn";
export function Tabs<T extends string>({ tabs, value, onChange }: { tabs: { id: T; label: string; count?: number }[]; value: T; onChange: (v: T) => void }) {
  return (
    <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-line">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={value === t.id} onClick={() => onChange(t.id)}
          className={cn("-mb-px whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium transition-colors",
            value === t.id ? "border-brand-600 text-brand-700" : "border-transparent text-muted hover:text-ink")}>
          {t.label}{t.count != null && <span className="ml-2 rounded-full bg-canvas px-1.5 py-0.5 text-xs text-muted">{t.count}</span>}
        </button>
      ))}
    </div>
  );
}
