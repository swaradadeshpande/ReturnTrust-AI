import type { HTMLAttributes, ReactNode, TdHTMLAttributes, ThHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export const TableWrap = ({ children, className }: { children: ReactNode; className?: string }) =>
  <div className={cn("overflow-x-auto", className)}><table className="w-full min-w-[640px] text-left text-sm">{children}</table></div>;
export const THead = ({ children }: { children: ReactNode }) =>
  <thead className="border-b border-line bg-canvas/70 text-xs uppercase tracking-wide text-muted">{children}</thead>;
export const Th = ({ className, ...p }: ThHTMLAttributes<HTMLTableCellElement>) => <th scope="col" className={cn("px-4 py-2.5 font-medium", className)} {...p} />;
export const Td = ({ className, ...p }: TdHTMLAttributes<HTMLTableCellElement>) => <td className={cn("px-4 py-3 align-middle", className)} {...p} />;
export const Tr = ({ className, ...p }: HTMLAttributes<HTMLTableRowElement>) => <tr className={cn("border-b border-line last:border-0", className)} {...p} />;
