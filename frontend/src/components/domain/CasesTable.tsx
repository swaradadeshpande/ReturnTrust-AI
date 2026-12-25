import { Link } from "react-router-dom";
import { TableWrap, THead, Th, Td, Tr } from "@/components/ui/Table";
import { DecisionBadge, RiskBadge, StatusBadge } from "./Badges";
import { formatDateTime, formatINR } from "@/lib/format";
import type { CaseRow } from "@/types/api";

export function CasesTable({ rows, onClaim, claiming }: { rows: CaseRow[]; onClaim?: (id: string) => void; claiming?: string | null }) {
  return (
    <TableWrap>
      <THead><tr><Th>Case</Th><Th>Customer</Th><Th>Item</Th><Th>Risk</Th><Th>Decision</Th><Th>Status</Th><Th>Assigned to</Th><Th>Opened</Th>{onClaim && <Th><span className="sr-only">Actions</span></Th>}</tr></THead>
      <tbody>
        {rows.map((c) => (
          <Tr key={c.case_id} className="hover:bg-canvas/60">
            <Td><Link className="font-mono text-xs text-brand-700 hover:underline" to={`/cases/${c.case_id}`}>{c.case_id}</Link></Td>
            <Td><Link className="hover:underline" to={`/customers/${c.customer_id}`}>{c.customer_id}</Link></Td>
            <Td>{c.product_category}<span className="block text-xs text-faint">{formatINR(c.order_value)}</span></Td>
            <Td><RiskBadge score={c.risk_score} /></Td>
            <Td><DecisionBadge decision={c.decision} /></Td>
            <Td><StatusBadge status={c.status} /></Td>
            <Td className="text-xs">{c.assigned_reviewer ?? <span className="text-faint">Unassigned</span>}</Td>
            <Td className="whitespace-nowrap text-xs text-muted">{formatDateTime(c.timestamp)}</Td>
            {onClaim && <Td>{c.status !== "RESOLVED" && !c.assigned_reviewer &&
              <button className="rounded-lg border border-line px-2.5 py-1 text-xs font-medium text-brand-700 hover:bg-brand-50 disabled:opacity-50"
                disabled={claiming === c.case_id} onClick={() => onClaim(c.case_id)}>{claiming === c.case_id ? "Claiming…" : "Claim"}</button>}</Td>}
          </Tr>
        ))}
      </tbody>
    </TableWrap>
  );
}
