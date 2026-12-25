import { Link } from "react-router-dom";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { EmptyState } from "@/components/ui/States";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { Badge } from "@/components/ui/Badge";
import { DecisionBadge, RiskBadge, SeverityBadge, StatusBadge } from "./Badges";
import { formatDateTime, formatINR, formatPct, humanize } from "@/lib/format";
import type { CaseDetail } from "@/types/api";

export function TimelineCard({ rows, currentReturnId }: { rows: CaseDetail["customer_timeline"]; currentReturnId?: string }) {
  return (
    <Card><CardHeader title="Customer return history" subtitle="All returns scored for this customer" />
      {rows.length === 0 ? <EmptyState title="No history" /> : (
        <TableWrap>
          <THead><tr><Th>When</Th><Th>Category</Th><Th className="text-right">Value</Th><Th>Risk</Th><Th>Decision</Th><Th>Case</Th></tr></THead>
          <tbody>{rows.map((t) => (
            <Tr key={t.return_id} className={t.return_id === currentReturnId ? "bg-brand-50/50" : ""}>
              <Td className="whitespace-nowrap text-xs text-muted">{formatDateTime(t.timestamp)}</Td><Td>{t.product_category}</Td>
              <Td className="text-right tabular-nums">{formatINR(t.order_value)}</Td><Td><RiskBadge score={t.risk_score} /></Td><Td><DecisionBadge decision={t.decision} /></Td>
              <Td>{t.case_id ? <Link className="inline-flex flex-col gap-1" to={`/cases/${t.case_id}`}><span className="font-mono text-xs text-brand-700 hover:underline">{t.case_id}</span><StatusBadge status={t.case_status} /></Link> : "—"}</Td>
            </Tr>))}</tbody>
        </TableWrap>)}
    </Card>
  );
}

export function PatternsCard({ patterns }: { patterns: CaseDetail["patterns"] }) {
  return (
    <Card><CardHeader title="Behaviour patterns" subtitle="Rule-based detectors over this customer's history" />
      {patterns.length === 0 ? <EmptyState title="No suspicious patterns" message="None of the pattern detectors fired." /> : (
        <ul className="divide-y divide-line">{patterns.map((p) => (
          <li key={p.pattern_type} className="space-y-1.5 p-4">
            <div className="flex flex-wrap items-center gap-2"><span className="text-sm font-semibold">{humanize(p.pattern_type)}</span><SeverityBadge severity={p.severity} />
              <Badge tone="neutral">confidence {formatPct(p.confidence, 0)}</Badge>{p.recommended_review && <Badge tone="red">Review recommended</Badge>}</div>
            <ul className="list-disc space-y-0.5 pl-5 text-sm text-muted">{p.evidence.map((e, i) => <li key={i}>{e}</li>)}</ul>
          </li>))}</ul>)}
    </Card>
  );
}

export function RelatedAccountsCard({ data }: { data: CaseDetail["related_accounts"] }) {
  return (
    <Card><CardHeader title="Related accounts" subtitle="Other customers sharing a device with this one" />
      {data.related_accounts.length === 0 ? <EmptyState title="No linked accounts" message={data.note ?? "No other account shares this customer's device."} /> : (
        <CardBody className="space-y-3">
          {data.flag && <p className="rounded-lg bg-amber-50 p-3 text-sm text-amber-800">{data.flag}</p>}
          <ul className="space-y-2">{data.related_accounts.map((a) => (
            <li key={a.related_customer_id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line p-3 text-sm">
              <div><Link className="font-medium text-brand-700 hover:underline" to={`/customers/${a.related_customer_id}`}>{a.related_customer_id}</Link>
                <p className="text-xs text-muted">Shared device {a.shared_device_id} · {a.their_categories_returned.join(", ") || "no returns"}</p></div>
              <span className="tabular-nums text-muted">{formatINR(a.their_total_return_value)} returned</span>
            </li>))}</ul>
        </CardBody>)}
    </Card>
  );
}
