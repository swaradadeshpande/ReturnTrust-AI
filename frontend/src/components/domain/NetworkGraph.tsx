import { useMemo } from "react";
import type { NetworkCluster } from "@/types/api";

/** Bipartite customer ↔ device graph drawn as SVG (customers on a ring, devices in the centre). No graph library needed at this scale. */
export function NetworkGraph({ cluster, onSelect }: { cluster: NetworkCluster; onSelect?: (customerId: string) => void }) {
  const W = 520, H = 360, cx = W / 2, cy = H / 2;
  const { customers, devices } = useMemo(() => {
    const cs = cluster.customer_ids.map((id, i) => {
      const a = (2 * Math.PI * i) / cluster.customer_ids.length - Math.PI / 2;
      return { id, x: cx + 150 * Math.cos(a), y: cy + 130 * Math.sin(a) };
    });
    const n = cluster.shared_devices.length;
    const ds = cluster.shared_devices.map((id, i) => ({ id, x: n === 1 ? cx : cx + 50 * Math.cos((2 * Math.PI * i) / n), y: n === 1 ? cy : cy + 50 * Math.sin((2 * Math.PI * i) / n) }));
    return { customers: cs, devices: ds };
  }, [cluster, cx, cy]);
  const pos = (id: string, list: { id: string; x: number; y: number }[]) => list.find((n) => n.id === id)!;

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-auto w-full" role="img" aria-label={`Network of ${cluster.cluster_size} linked accounts`}>
      {cluster.links.map((l, i) => { const a = pos(l.customer_id, customers), b = pos(l.device_id, devices);
        return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#bfd1ff" strokeWidth={2} />; })}
      {devices.map((d) => (<g key={d.id}><rect x={d.x - 56} y={d.y - 13} width={112} height={26} rx={8} fill="#e6deff" stroke="#7c5cf0" />
        <text x={d.x} y={d.y + 4} textAnchor="middle" fontSize={10} fill="#4b2fb5">{d.id.length > 20 ? `${d.id.slice(0, 19)}…` : d.id}</text></g>))}
      {customers.map((c) => (
        <g key={c.id} className={onSelect ? "cursor-pointer" : ""} onClick={() => onSelect?.(c.id)} tabIndex={onSelect ? 0 : undefined}
          onKeyDown={(e) => { if (e.key === "Enter") onSelect?.(c.id); }} role={onSelect ? "link" : undefined} aria-label={`Customer ${c.id}`}>
          <circle cx={c.x} cy={c.y} r={22} fill="#fff" stroke="#3b6cf0" strokeWidth={2} />
          <text x={c.x} y={c.y + 3.5} textAnchor="middle" fontSize={9} fontWeight={600} fill="#17233f">{c.id.replace("CUST-", "")}</text>
        </g>))}
    </svg>
  );
}
