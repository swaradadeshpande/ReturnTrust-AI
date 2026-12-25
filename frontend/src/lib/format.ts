const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });
const num = new Intl.NumberFormat("en-IN");

export const formatINR = (v: number | null | undefined) => (v == null || Number.isNaN(v) ? "—" : inr.format(v));
export const formatNumber = (v: number | null | undefined) => (v == null ? "—" : num.format(v));
export const formatPct = (v: number | null | undefined, digits = 1) => (v == null ? "—" : `${(v * 100).toFixed(digits)}%`);

/** The backend sends risk_score on a 0-100 scale. */
export const formatScore = (v: number | null | undefined) => (v == null ? "—" : v.toFixed(1));

/** Timestamps from the API are naive UTC (no 'Z'); treat them as UTC. */
export function parseTs(ts: string | null | undefined): Date | null {
  if (!ts) return null;
  const hasTz = /[zZ]|[+-]\d\d:?\d\d$/.test(ts);
  const d = new Date(hasTz ? ts : `${ts}Z`);
  return Number.isNaN(d.getTime()) ? null : d;
}
export function formatDateTime(ts: string | null | undefined) {
  const d = parseTs(ts);
  return d ? d.toLocaleString("en-IN", { day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";
}
export function formatDate(ts: string | null | undefined) {
  const d = parseTs(ts);
  return d ? d.toLocaleDateString("en-IN", { day: "2-digit", month: "short", year: "numeric" }) : "—";
}
export function timeAgo(ts: string | null | undefined, now = Date.now()) {
  const d = parseTs(ts);
  if (!d) return "never";
  const s = Math.max(0, Math.round((now - d.getTime()) / 1000));
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

export const humanize = (s: string | null | undefined) =>
  !s ? "—" : s.toLowerCase().replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
