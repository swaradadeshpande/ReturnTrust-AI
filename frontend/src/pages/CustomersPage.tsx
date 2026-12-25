import { useState } from "react";
import { Link } from "react-router-dom";
import { Search, Users } from "lucide-react";
import { customersApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useDebounce } from "@/hooks/useDebounce";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Form";
import { Pagination } from "@/components/ui/Pagination";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { RiskBadge } from "@/components/domain/Badges";
import { formatDate, formatINR } from "@/lib/format";

const PAGE = 20;
export default function CustomersPage() {
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);
  const q = useDebounce(search);
  const { data, loading, error, reload } = useAsync(() => customersApi.listCustomers({ search: q, limit: PAGE, offset }), [q, offset]);
  return (
    <>
      <PageHeader title="Customer trust profiles" subtitle="Customers with at least one scored return. Names are never shown — only IDs." />
      <Card>
        <div className="border-b border-line p-4"><div className="relative max-w-md"><Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-faint" />
          <Input aria-label="Search customers" className="pl-9" placeholder="Search by customer ID or city" value={search} onChange={(e) => { setSearch(e.target.value); setOffset(0); }} /></div></div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <TableSkeleton cols={7} /> :
          !data || data.items.length === 0 ? <EmptyState icon={Users} title={q ? "No customers match" : "No customers yet"} message={q ? "Try a different search." : "Customers appear once a return is scored."} /> : (
            <div className={loading ? "opacity-60" : ""}>
              <TableWrap><THead><tr><Th>Customer</Th><Th>City</Th><Th>Account age</Th><Th className="text-right">Returns</Th><Th>Avg risk</Th><Th>Max risk</Th><Th className="text-right">Returned value</Th><Th>Last return</Th></tr></THead>
                <tbody>{data.items.map((c) => (
                  <Tr key={c.customer_id} className="hover:bg-canvas/60">
                    <Td><Link className="font-medium text-brand-700 hover:underline" to={`/customers/${c.customer_id}`}>{c.customer_id}</Link></Td><Td>{c.city}</Td>
                    <Td className="text-muted">{c.account_age_days} d</Td><Td className="text-right tabular-nums">{c.total_returns}</Td>
                    <Td><RiskBadge score={c.avg_risk_score} /></Td><Td><RiskBadge score={c.max_risk_score} /></Td>
                    <Td className="text-right tabular-nums">{formatINR(c.total_return_value)}</Td><Td className="whitespace-nowrap text-xs text-muted">{formatDate(c.last_return_at)}</Td>
                  </Tr>))}</tbody></TableWrap>
              <Pagination offset={offset} limit={PAGE} total={data.total} onChange={setOffset} />
            </div>)}
      </Card>
    </>
  );
}
