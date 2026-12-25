import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "./Button";

export function Pagination({ offset, limit, total, onChange }: { offset: number; limit: number; total: number; onChange: (offset: number) => void }) {
  if (total <= limit) return total ? <p className="px-5 py-3 text-xs text-muted">{total} result{total === 1 ? "" : "s"}</p> : null;
  const from = offset + 1, to = Math.min(offset + limit, total);
  return (
    <div className="flex items-center justify-between border-t border-line px-5 py-3">
      <p className="text-xs text-muted">Showing {from}–{to} of {total}</p>
      <div className="flex gap-2">
        <Button variant="secondary" size="sm" disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))} aria-label="Previous page"><ChevronLeft className="h-4 w-4" /></Button>
        <Button variant="secondary" size="sm" disabled={to >= total} onClick={() => onChange(offset + limit)} aria-label="Next page"><ChevronRight className="h-4 w-4" /></Button>
      </div>
    </div>
  );
}
