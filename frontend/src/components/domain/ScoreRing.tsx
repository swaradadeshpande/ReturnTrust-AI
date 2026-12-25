import { LEVEL_COLOR, levelFromScore } from "@/lib/risk";

/** Circular 0-100 gauge. `invert` colours high values as good (used for trust score). */
export function ScoreRing({ value, label, size = 120, invert = false }: { value: number; label: string; size?: number; invert?: boolean }) {
  const v = Math.max(0, Math.min(100, value));
  const level = levelFromScore(invert ? 100 - v : v);
  const color = LEVEL_COLOR[level];
  const r = size / 2 - 9, c = 2 * Math.PI * r;
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={`${label}: ${v.toFixed(1)} out of 100`}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="#e9eef7" strokeWidth="9" />
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke={color} strokeWidth="9" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} />
      </svg>
      <div className="absolute text-center">
        <div className="text-2xl font-semibold text-ink">{v.toFixed(1)}</div>
        <div className="text-[11px] uppercase tracking-wide text-muted">{label}</div>
      </div>
    </div>
  );
}
