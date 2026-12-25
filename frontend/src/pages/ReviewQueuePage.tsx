import { useMemo, useState } from "react";
import { ClipboardCheck } from "lucide-react";
import { casesApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { useAuth } from "@/context/AuthContext";
import { useToast } from "@/context/ToastContext";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card } from "@/components/ui/Card";
import { Tabs } from "@/components/ui/Tabs";
import { TableSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { CasesTable } from "@/components/domain/CasesTable";
import { errorMessage } from "@/lib/errors";

type Tab = "mine" | "unassigned" | "all" | "done";

/**
 * The reviewer's work queue. Claiming a case assigns it to you; the decision itself is
 * recorded on the case page (reviewer identity always comes from your login on the server).
 */
export default function ReviewQueuePage() {
  const { user } = useAuth();
  const toast = useToast();
  const [tab, setTab] = useState<Tab>("unassigned");
  const [claiming, setClaiming] = useState<string | null>(null);
  const { data, loading, error, reload } = useAsync(() => casesApi.listCases({ limit: 500 }), []);

  const open = useMemo(() => (data ?? []).filter((c) => c.status !== "RESOLVED").sort((a, b) => b.risk_score - a.risk_score), [data]);
  const sets: Record<Tab, typeof open> = useMemo(() => ({
    mine: open.filter((c) => c.assigned_reviewer === user?.email),
    unassigned: open.filter((c) => !c.assigned_reviewer),
    all: open,
    done: (data ?? []).filter((c) => c.status === "RESOLVED"),
  }), [open, data, user]);

  const claim = async (id: string) => {
    setClaiming(id);
    try { await casesApi.assignCase(id, user!.email); toast.success("Case claimed", `${id} is now assigned to you.`); reload(); }
    catch (e) { toast.error("Couldn't claim the case", errorMessage(e)); }
    finally { setClaiming(null); }
  };

  return (
    <>
      <PageHeader title="Human review" subtitle="Open cases, highest risk first. Claim a case, investigate it, then record your decision on the case page." />
      <Card>
        <div className="px-4 pt-2">
          <Tabs<Tab> value={tab} onChange={setTab} tabs={[
            { id: "unassigned", label: "Unassigned", count: sets.unassigned.length }, { id: "mine", label: "My cases", count: sets.mine.length },
            { id: "all", label: "All open", count: sets.all.length }, { id: "done", label: "Decided", count: sets.done.length }]} />
        </div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading ? <TableSkeleton cols={8} /> :
          sets[tab].length === 0 ? <EmptyState icon={ClipboardCheck} title={tab === "mine" ? "You have no claimed cases" : "Nothing in this queue"} message={tab === "unassigned" ? "Every open case already has an owner." : undefined} /> :
            <CasesTable rows={sets[tab]} onClaim={tab === "done" ? undefined : claim} claiming={claiming} />}
      </Card>
    </>
  );
}
