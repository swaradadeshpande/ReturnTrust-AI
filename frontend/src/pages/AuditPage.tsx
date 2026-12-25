import { useState } from "react";
import { Link } from "react-router-dom";
import { ScrollText, Search } from "lucide-react";
import { auditApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useDebounce } from "@/hooks/useDebounce";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input, Select } from "@/components/ui/Form";
import { Badge } from "@/components/ui/Badge";
import { Modal } from "@/components/ui/Modal";
import { Pagination } from "@/components/ui/Pagination";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { Td, Th, THead, TableWrap, Tr } from "@/components/ui/Table";
import { formatDateTime, humanize } from "@/lib/format";
import type { AuditEvent } from "@/types/api";

const PAGE = 25;
export default function AuditPage() {
  const [search, setSearch] = useState(""); const [type, setType] = useState(""); const [actor, setActor] = useState("");
  const [offset, setOffset] = useState(0); const [open, setOpen] = useState<AuditEvent | null>(null);
  const q = useDebounce(search);
  const { data, loading, error, reload } = useAsync(() => auditApi.getAudit({ search: q, event_type: type, actor, limit: PAGE, offset }), [q, type, actor, offset]);
  const filtered = !!(q || type || actor);
  const set = <T,>(f: (v: T) => void) => (v: T) => { f(v); setOffset(0); };

  return (
    <>
      <PageHeader title="Audit logs" subtitle="Every score, decision, assignment, login and user change — who did what, and when. Entries are append-only." />
      <Card>
        <div className="grid gap-3 border-b border-line p-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="relative"><Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-faint" />
            <Input aria-label="Search audit logs" className="pl-9" placeholder="Search events…" value={search} onChange={(e) => set(setSearch)(e.target.value)} /></div>
          <Select aria-label="Event type" value={type} onChange={(e) => set(setType)(e.target.value)}><option value="">All event types</option>{data?.available_event_types.map((t) => <option key={t} value={t}>{humanize(t)}</option>)}</Select>
          <Select aria-label="Actor" value={actor} onChange={(e) => set(setActor)(e.target.value)}><option value="">All actors</option>{data?.available_actors.map((a) => <option key={a} value={a}>{a}</option>)}</Select>
          {filtered && <Button variant="ghost" onClick={() => { setSearch(""); setType(""); setActor(""); setOffset(0); }}>Clear filters</Button>}
        </div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading && !data ? <TableSkeleton cols={5} rows={8} /> :
          !data || data.events.length === 0 ? <EmptyState icon={ScrollText} title={filtered ? "No events match" : "No events yet"} message={filtered ? "Try clearing a filter." : undefined} /> : (
            <div className={loading ? "opacity-60" : ""}>
              <TableWrap><THead><tr><Th>Time</Th><Th>Event</Th><Th>Actor</Th><Th>Case</Th><Th><span className="sr-only">Details</span></Th></tr></THead>
                <tbody>{data.events.map((e) => (
                  <Tr key={e.id} className="hover:bg-canvas/60">
                    <Td className="whitespace-nowrap text-xs text-muted">{formatDateTime(e.timestamp)}</Td><Td><Badge tone="brand">{humanize(e.event_type)}</Badge></Td>
                    <Td className="text-xs">{e.actor}</Td>
                    <Td>{e.case_id ? <Link className="font-mono text-xs text-brand-700 hover:underline" to={`/cases/${e.case_id}`}>{e.case_id}</Link> : "—"}</Td>
                    <Td><button className="text-xs font-medium text-brand-700 hover:underline" onClick={() => setOpen(e)}>Details</button></Td>
                  </Tr>))}</tbody></TableWrap>
              <Pagination offset={offset} limit={PAGE} total={data.total} onChange={setOffset} />
            </div>)}
      </Card>
      <Modal open={!!open} onClose={() => setOpen(null)} title={open ? humanize(open.event_type) : ""}>
        {open && (<dl className="space-y-2 text-sm">
          <div className="flex justify-between"><dt className="text-muted">Event ID</dt><dd className="font-mono">{open.id}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Time</dt><dd>{formatDateTime(open.timestamp)}</dd></div>
          <div className="flex justify-between"><dt className="text-muted">Actor</dt><dd>{open.actor}</dd></div>
          <div><dt className="mb-1 text-muted">Metadata</dt><dd><pre className="max-h-64 overflow-auto rounded-lg bg-canvas p-3 font-mono text-xs">{JSON.stringify(open.metadata ?? {}, null, 2)}</pre></dd></div>
        </dl>)}
      </Modal>
    </>
  );
}
