import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";

export interface Crumb { label: string; to?: string }
export function Breadcrumbs({ items }: { items: Crumb[] }) {
  return (
    <nav aria-label="Breadcrumb" className="min-w-0">
      <ol className="flex items-center gap-1 overflow-hidden text-sm text-muted">
        {items.map((c, i) => (
          <li key={i} className="flex min-w-0 items-center gap-1">
            {i > 0 && <ChevronRight className="h-3.5 w-3.5 shrink-0 text-faint" />}
            {c.to && i < items.length - 1 ? <Link to={c.to} className="truncate hover:text-brand-700">{c.label}</Link>
              : <span className="truncate font-medium text-ink" aria-current={i === items.length - 1 ? "page" : undefined}>{c.label}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
