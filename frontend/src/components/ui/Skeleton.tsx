import { cn } from "@/lib/cn";
export const Skeleton = ({ className }: { className?: string }) => <div aria-hidden className={cn("skeleton h-4 w-full", className)} />;

export function TableSkeleton({ rows = 6, cols = 5 }: { rows?: number; cols?: number }) {
  return (
    <div role="status" aria-label="Loading" className="space-y-3 p-5">
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className="flex gap-4">{Array.from({ length: cols }).map((_, c) => <Skeleton key={c} className="h-5 flex-1" />)}</div>
      ))}
    </div>
  );
}
export function CardSkeleton({ height = "h-64" }: { height?: string }) {
  return <div role="status" aria-label="Loading" className="p-5"><Skeleton className={height} /></div>;
}
