import { BarChart3, ClipboardCheck, FileSearch, FlaskConical, Gauge, Network, ScrollText, Search, ShieldCheck, SlidersHorizontal, Undo2, UserCog, Users, type LucideIcon } from "lucide-react";
import type { Permission } from "@/types/api";

export interface NavItem { to: string; label: string; icon: LucideIcon; permission: Permission; group: string }

/** Single source of truth for the sidebar AND for route guards (see App.tsx). */
export const NAV: NavItem[] = [
  { to: "/", label: "Dashboard", icon: BarChart3, permission: "analytics:read", group: "Overview" },
  { to: "/returns", label: "Return requests", icon: Undo2, permission: "returns:read", group: "Overview" },
  { to: "/assess", label: "Risk assessment", icon: Gauge, permission: "returns:score", group: "Overview" },
  { to: "/explain", label: "Risk explanation", icon: Search, permission: "cases:read", group: "Investigate" },
  { to: "/cases", label: "Case investigation", icon: FileSearch, permission: "cases:read", group: "Investigate" },
  { to: "/review", label: "Human review", icon: ClipboardCheck, permission: "review:decide", group: "Investigate" },
  { to: "/customers", label: "Customer trust", icon: Users, permission: "customers:read", group: "Investigate" },
  { to: "/network", label: "Network intelligence", icon: Network, permission: "intel:read", group: "Investigate" },
  { to: "/policy", label: "Policy simulator", icon: SlidersHorizontal, permission: "simulator:use", group: "Simulate" },
  { to: "/what-if", label: "What-if simulator", icon: FlaskConical, permission: "simulator:use", group: "Simulate" },
  { to: "/monitoring", label: "Model monitoring", icon: ShieldCheck, permission: "model:read", group: "Govern" },
  { to: "/audit", label: "Audit logs", icon: ScrollText, permission: "audit:read", group: "Govern" },
  { to: "/users", label: "Users & roles", icon: UserCog, permission: "users:manage", group: "Govern" },
];
