import { Link } from "react-router-dom";
import { TableWrap, THead, Th, Td, Tr } from "@/components/ui/Table";
import { DecisionBadge, RiskBadge, StatusBadge } from "./Badges";
import { formatDateTime, formatINR } from "@/lib/format";
import type { ReturnRow } from "@/types/api";

export function ReturnsTable({ rows }: { rows: ReturnRow[] }) {
  return (
    <TableWrap>
      <THead><tr><Th>Return</Th><Th>Customer</Th><Th>Category</Th><Th className="text-right">Value</Th><Th>Risk</Th><Th>Decision</Th><Th>Case</Th><Th>Created</Th></tr></THead>
      <tbody>
        {rows.map((r) => (
          <Tr key={r.return_id} className="hover:bg-canvas/60">
            <Td className="font-mono text-xs">{r.return_id}</Td>
            <Td><Link className="text-brand-700 hover:underline" to={`/customers/${r.customer_id}`}>{r.customer_id}</Link></Td>
            <Td>{r.product_category}<span className="block text-xs text-faint">{r.payment_mode} · {r.return_reason}</span></Td>
            <Td className="text-right tabular-nums">{formatINR(r.order_value)}</Td>
            <Td><RiskBadge score={r.risk_score} /></Td>
            <Td><DecisionBadge decision={r.decision} /></Td>
            <Td>{r.case_id ? <Link className="inline-flex flex-col gap-1 hover:underline" to={`/cases/${r.case_id}`}><span className="font-mono text-xs text-brand-700">{r.case_id}</span><StatusBadge status={r.case_status} /></Link> : "—"}</Td>
            <Td className="whitespace-nowrap text-xs text-muted">{formatDateTime(r.created_at)}</Td>
          </Tr>
        ))}
      </tbody>
    </TableWrap>
  );
}
