import { useMemo, useState } from "react";
import { FolderOpen } from "lucide-react";
import { casesApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Tabs } from "@/components/ui/Tabs";
import { Input } from "@/components/ui/Form";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { CasesTable } from "@/components/domain/CasesTable";

type Tab = "ALL" | "HIGH_RISK" | "HUMAN_REVIEW" | "NEW" | "RESOLVED";

export default function CasesPage() {
  const [tab, setTab] = useState<Tab>("ALL");
  const [search, setSearch] = useState("");
  const { data, loading, error, reload } = useAsync(() => casesApi.listCases({ limit: 500 }), []);

  const counts = useMemo(() => {
    const c: Record<string, number> = { ALL: data?.length ?? 0 };
    data?.forEach((x) => { c[x.status] = (c[x.status] ?? 0) + 1; });
    return c;
  }, [data]);
  const rows = useMemo(() => (data ?? [])
    .filter((c) => tab === "ALL" || c.status === tab)
    .filter((c) => !search || [c.case_id, c.customer_id, c.order_id, c.product_category].some((v) => v.toLowerCase().includes(search.toLowerCase()))), [data, tab, search]);

  return (
    <>
      <PageHeader title="Case investigation" subtitle="Every scored return opens a case. Open one to see the evidence behind its risk score." />
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 pt-2">
          <Tabs<Tab> value={tab} onChange={setTab} tabs={[
            { id: "ALL", label: "All", count: counts.ALL }, { id: "HIGH_RISK", label: "High risk", count: counts.HIGH_RISK ?? 0 },
            { id: "HUMAN_REVIEW", label: "In review", count: counts.HUMAN_REVIEW ?? 0 }, { id: "NEW", label: "New", count: counts.NEW ?? 0 },
            { id: "RESOLVED", label: "Resolved", count: counts.RESOLVED ?? 0 }]} />
          <Input aria-label="Search cases" className="mb-2 w-full sm:w-72" placeholder="Search case, customer, order…" value={search} onChange={(e) => setSearch(e.target.value)} />
        </div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <TableSkeleton cols={8} /> :
          rows.length === 0 ? <EmptyState icon={FolderOpen} title="No cases here" message={data?.length ? "Nothing matches this tab or search." : "Cases appear as soon as a return is scored."} /> : <CasesTable rows={rows} />}
      </Card>
    </>
  );
}
