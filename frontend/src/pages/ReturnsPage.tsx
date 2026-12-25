import { useState } from "react";
import { Link } from "react-router-dom";
import { Inbox, Search } from "lucide-react";
import { returnsApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useDebounce } from "@/hooks/useDebounce";
import { useAuth } from "@/context/AuthContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input, Select } from "@/components/ui/Form";
import { Pagination } from "@/components/ui/Pagination";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { ReturnsTable } from "@/components/domain/ReturnsTable";
import { DECISION_META } from "@/lib/risk";
import type { Decision } from "@/types/api";

const PAGE = 20;

export default function ReturnsPage() {
  const { can } = useAuth();
  const [search, setSearch] = useState("");
  const [decision, setDecision] = useState<Decision | "">("");
  const [minScore, setMinScore] = useState("");
  const [offset, setOffset] = useState(0);
  const q = useDebounce(search);

  const { data, loading, error, reload } = useAsync(() => returnsApi.listReturns({
    search: q, decision, min_score: minScore === "" ? undefined : Number(minScore), limit: PAGE, offset,
  }), [q, decision, minScore, offset]);

  const reset = <T,>(set: (v: T) => void) => (v: T) => { set(v); setOffset(0); };
  const filtered = !!(q || decision || minScore);

  return (
    <>
      <PageHeader title="Return requests" subtitle="Every return the platform has scored, newest first."
        actions={can("returns:score") && <Link to="/assess"><Button>New assessment</Button></Link>} />
      <Card>
        <div className="grid gap-3 border-b border-line p-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative lg:col-span-2"><Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-faint" />
            <Input aria-label="Search returns" className="pl-9" placeholder="Search by return, order, customer ID or category" value={search} onChange={(e) => reset(setSearch)(e.target.value)} /></div>
          <Select aria-label="Filter by decision" value={decision} onChange={(e) => reset(setDecision)(e.target.value as Decision | "")}>
            <option value="">All decisions</option>{Object.entries(DECISION_META).map(([k, m]) => <option key={k} value={k}>{m.label}</option>)}
          </Select>
          <Input aria-label="Minimum risk score" type="number" min={0} max={100} placeholder="Min risk score (0–100)" value={minScore} onChange={(e) => reset(setMinScore)(e.target.value)} />
        </div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <TableSkeleton cols={8} /> :
          !data || data.items.length === 0 ? <EmptyState icon={Inbox} title={filtered ? "No returns match these filters" : "No returns yet"} message={filtered ? "Try clearing a filter." : "Score a return to see it here."}
            action={filtered ? <Button variant="secondary" onClick={() => { setSearch(""); setDecision(""); setMinScore(""); setOffset(0); }}>Clear filters</Button> : undefined} /> : (
            <div className={loading ? "opacity-60 transition-opacity" : ""}><ReturnsTable rows={data.items} /><Pagination offset={offset} limit={PAGE} total={data.total} onChange={setOffset} /></div>
          )}
      </Card>
    </>
  );
}
