import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Network } from "lucide-react";
import { networkApi } from "@/api";
import { useAsync } from "@/hooks/useAsync";
import { PageHeader } from "@/components/ui/PageHeader";
import { Card, CardBody, CardHeader } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { CardSkeleton } from "@/components/ui/Skeleton";
import { EmptyState, ErrorState } from "@/components/ui/States";
import { NetworkGraph } from "@/components/domain/NetworkGraph";
import { cn } from "@/lib/cn";
import { formatINR } from "@/lib/format";

export default function NetworkPage() {
  const navigate = useNavigate();
  const { data, loading, error, reload } = useAsync(networkApi.getNetwork, []);
  const [sel, setSel] = useState(0);
  const cluster = data?.clusters[Math.min(sel, (data?.clusters.length ?? 1) - 1)];

  return (
    <>
      <PageHeader title="Network intelligence" subtitle="Groups of accounts that share a device — a common sign of coordinated return abuse. Click an account to open its profile." />
      {error ? <Card><ErrorState message={error} onRetry={reload} /></Card> : loading ? <Card><CardSkeleton /></Card> :
        !data || data.clusters.length === 0 ? <Card><EmptyState icon={Network} title="No linked accounts found" message="No two customers share a device yet. Rings appear automatically as returns are scored." /></Card> : (
          <div className="grid gap-4 lg:grid-cols-[20rem_1fr]">
            <Card><CardHeader title={`${data.cluster_count} cluster${data.cluster_count === 1 ? "" : "s"}`} subtitle="Largest returned value first" />
              <ul className="max-h-[32rem] divide-y divide-line overflow-y-auto">{data.clusters.map((c, i) => (
                <li key={i}><button onClick={() => setSel(i)} aria-pressed={i === sel} className={cn("w-full p-4 text-left hover:bg-canvas", i === sel && "bg-brand-50")}>
                  <p className="text-sm font-semibold">{c.cluster_size} accounts</p><p className="text-xs text-muted">{c.shared_devices.length} shared device{c.shared_devices.length === 1 ? "" : "s"} · {formatINR(c.total_return_value)} returned</p></button></li>))}</ul></Card>
            {cluster && (
              <Card><CardHeader title="Cluster graph" subtitle={cluster.flag} /><CardBody className="space-y-4">
                <NetworkGraph cluster={cluster} onSelect={(id) => navigate(`/customers/${id}`)} />
                <div className="flex flex-wrap gap-2 text-xs"><span className="text-muted">Categories:</span>{cluster.categories_involved.map((c) => <Badge key={c} tone="brand">{c}</Badge>)}</div>
                <div className="flex flex-wrap gap-4 text-xs text-muted"><span><span className="mr-1 inline-block h-3 w-3 rounded-full border-2 border-brand-500 align-middle" />Customer</span><span><span className="mr-1 inline-block h-3 w-4 rounded border border-accent-500 bg-accent-100 align-middle" />Shared device</span></div>
              </CardBody></Card>)}
          </div>)}
    </>
  );
}
