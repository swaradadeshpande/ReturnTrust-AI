import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { AXIS, COLORS, DECISION_COLOR, GRID, tooltipStyle } from "./theme";
import { DECISION_META } from "@/lib/risk";
import type { DashboardData, Decision } from "@/types/api";

const H = 260;

export function VolumeChart({ data }: { data: DashboardData["volume_by_day"] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <AreaChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <defs>
          <linearGradient id="gTotal" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor={COLORS.brand} stopOpacity={0.25} /><stop offset="100%" stopColor={COLORS.brand} stopOpacity={0} /></linearGradient>
        </defs>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="date" {...AXIS} tickFormatter={(d: string) => d.slice(5)} tickLine={false} />
        <YAxis {...AXIS} allowDecimals={false} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={tooltipStyle} />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
        <Area type="monotone" dataKey="total" name="All returns" stroke={COLORS.brand} fill="url(#gTotal)" strokeWidth={2} />
        <Area type="monotone" dataKey="high_risk" name="High risk" stroke={COLORS.red} fill="none" strokeWidth={2} />
      </AreaChart>
    </ResponsiveContainer>
  );
}

export function DecisionDonut({ data }: { data: DashboardData["decision_distribution"] }) {
  const rows = data.map((d) => ({ ...d, name: DECISION_META[d.decision as Decision]?.label ?? d.decision }));
  return (
    <ResponsiveContainer width="100%" height={H}>
      <PieChart>
        <Pie data={rows} dataKey="count" nameKey="name" innerRadius={58} outerRadius={88} paddingAngle={2} stroke="none">
          {rows.map((r) => <Cell key={r.decision} fill={DECISION_COLOR[r.decision] ?? COLORS.slate} />)}
        </Pie>
        <Tooltip contentStyle={tooltipStyle} />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
      </PieChart>
    </ResponsiveContainer>
  );
}

export function ScoreHistogram({ data }: { data: DashboardData["risk_histogram"] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="bin" {...AXIS} tickLine={false} />
        <YAxis {...AXIS} allowDecimals={false} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#f1f5fb" }} />
        <Bar dataKey="count" name="Returns" fill={COLORS.accent} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function CategoryChart({ data }: { data: DashboardData["category_breakdown"] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="category" {...AXIS} tickLine={false} />
        <YAxis {...AXIS} allowDecimals={false} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={tooltipStyle} cursor={{ fill: "#f1f5fb" }} />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
        <Bar dataKey="count" name="Returns" fill={COLORS.brand} radius={[4, 4, 0, 0]} />
        <Bar dataKey="high_risk_count" name="High risk" fill={COLORS.red} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function DistributionChart({ data }: { data: { bin: string; reference: number; live: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="bin" {...AXIS} tickLine={false} />
        <YAxis {...AXIS} tickLine={false} axisLine={false} tickFormatter={(v: number) => `${Math.round(v * 100)}%`} />
        <Tooltip contentStyle={tooltipStyle} formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} cursor={{ fill: "#f1f5fb" }} />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
        <Bar dataKey="reference" name="Reference (test set)" fill={COLORS.slate} radius={[4, 4, 0, 0]} />
        <Bar dataKey="live" name="Live" fill={COLORS.brand} radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}

export function CalibrationChart({ data }: { data: { bin_range: string; mean_predicted_score: number; observed_abuse_rate: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <LineChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="bin_range" {...AXIS} tickLine={false} />
        <YAxis {...AXIS} domain={[0, 1]} tickLine={false} axisLine={false} />
        <Tooltip contentStyle={tooltipStyle} />
        <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
        <Line type="monotone" dataKey="mean_predicted_score" name="Predicted" stroke={COLORS.accent} strokeWidth={2} dot={{ r: 3 }} />
        <Line type="monotone" dataKey="observed_abuse_rate" name="Observed" stroke={COLORS.teal} strokeWidth={2} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}

export function SweepChart({ data }: { data: { threshold: number; net: number; precision: number; recall: number }[] }) {
  return (
    <ResponsiveContainer width="100%" height={H}>
      <LineChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <CartesianGrid stroke={GRID} vertical={false} />
        <XAxis dataKey="threshold" {...AXIS} tickLine={false} />
        <YAxis {...AXIS} tickLine={false} axisLine={false} tickFormatter={(v: number) => `₹${(v / 1000).toFixed(0)}k`} />
        <Tooltip contentStyle={tooltipStyle} formatter={(v) => `₹${Math.round(Number(v)).toLocaleString("en-IN")}`} />
        <Line type="monotone" dataKey="net" name="Net impact" stroke={COLORS.brand} strokeWidth={2} dot={{ r: 3 }} />
      </LineChart>
    </ResponsiveContainer>
  );
}
