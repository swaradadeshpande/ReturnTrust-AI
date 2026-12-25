import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { ChevronDown, KeyRound, LogOut, Menu, ShieldCheck, X } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { NAV } from "@/routes/nav";
import { Breadcrumbs, type Crumb } from "@/components/ui/Breadcrumbs";
import { ChangePasswordModal } from "@/forms/ChangePasswordModal";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/cn";
import { useToast } from "@/context/ToastContext";

const LABELS: Record<string, string> = Object.fromEntries(NAV.map((n) => [n.to.replace("/", ""), n.label]));
LABELS["new"] = "New"; LABELS["assess"] = "Risk assessment";

function crumbsFor(pathname: string): Crumb[] {
  const parts = pathname.split("/").filter(Boolean);
  const out: Crumb[] = [{ label: "Home", to: "/" }];
  let acc = "";
  parts.forEach((p, i) => {
    acc += `/${p}`;
    out.push({ label: i === 0 ? LABELS[p] ?? decodeURIComponent(p) : decodeURIComponent(p), to: acc });
  });
  return out;
}

export function AppLayout() {
  const { user, can, signOut } = useAuth();
  const [open, setOpen] = useState(false);
  const [menu, setMenu] = useState(false);
  const [pwOpen, setPwOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const toast = useToast();
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => { setOpen(false); }, [location.pathname]);
  useEffect(() => {
    const h = (e: MouseEvent) => { if (menuRef.current && !menuRef.current.contains(e.target as Node)) setMenu(false); };
    document.addEventListener("mousedown", h);
    return () => document.removeEventListener("mousedown", h);
  }, []);

  const items = NAV.filter((n) => can(n.permission));
  const groups = [...new Set(items.map((n) => n.group))];
  const crumbs = location.pathname === "/" ? [{ label: "Dashboard" }] : crumbsFor(location.pathname);

  const sidebar = (
    <nav aria-label="Main" className="flex h-full flex-col">
      <Link to="/" className="flex items-center gap-2.5 px-5 py-5">
        <span className="grid h-9 w-9 place-items-center rounded-xl bg-navy-800 text-white"><ShieldCheck className="h-5 w-5" /></span>
        <span><span className="block text-base font-semibold leading-tight text-navy-900">ReturnTrust AI</span><span className="block text-[11px] text-muted">Return-abuse risk platform</span></span>
      </Link>
      <div className="flex-1 space-y-5 overflow-y-auto px-3 pb-6">
        {groups.map((g) => (
          <div key={g}>
            <p className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-faint">{g}</p>
            {items.filter((n) => n.group === g).map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end={to === "/"}
                className={({ isActive }) => cn("flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  isActive ? "bg-brand-50 text-brand-700" : "text-muted hover:bg-canvas hover:text-ink")}>
                <Icon className="h-[18px] w-[18px]" />{label}
              </NavLink>
            ))}
          </div>
        ))}
      </div>
      <p className="border-t border-line px-5 py-3 text-[11px] leading-snug text-faint">Synthetic demo data. Decisions are advisory — a human confirms high-impact actions.</p>
    </nav>
  );

  return (
    <div className="min-h-full lg:grid lg:grid-cols-[16rem_1fr]">
      <aside className="sticky top-0 hidden h-screen border-r border-line bg-white lg:block">{sidebar}</aside>

      {open && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-navy-950/40" onClick={() => setOpen(false)} />
          <aside className="relative h-full w-72 max-w-[85vw] bg-white shadow-xl">
            <button aria-label="Close menu" className="absolute right-3 top-4 rounded p-1 text-muted" onClick={() => setOpen(false)}><X className="h-5 w-5" /></button>
            {sidebar}
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-line bg-white/90 px-4 backdrop-blur sm:px-6">
          <button aria-label="Open menu" className="rounded p-1.5 text-muted hover:bg-canvas lg:hidden" onClick={() => setOpen(true)}><Menu className="h-5 w-5" /></button>
          <div className="min-w-0 flex-1"><Breadcrumbs items={crumbs} /></div>
          <div className="relative" ref={menuRef}>
            <button onClick={() => setMenu((m) => !m)} aria-haspopup="menu" aria-expanded={menu}
              className="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-canvas">
              <span className="grid h-8 w-8 place-items-center rounded-full bg-accent-100 text-sm font-semibold text-accent-600">{user?.full_name.charAt(0).toUpperCase()}</span>
              <span className="hidden text-left sm:block"><span className="block text-sm font-medium leading-tight text-ink">{user?.full_name}</span><span className="block text-[11px] text-muted">{user?.role_label}</span></span>
              <ChevronDown className="h-4 w-4 text-faint" />
            </button>
            {menu && (
              <div role="menu" className="absolute right-0 mt-2 w-60 rounded-xl border border-line bg-white p-1.5 shadow-lg">
                <div className="px-3 py-2"><p className="truncate text-sm font-medium">{user?.email}</p><Badge tone="brand" className="mt-1">{user?.role_label}</Badge></div>
                <button role="menuitem" className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm hover:bg-canvas" onClick={() => { setMenu(false); setPwOpen(true); }}><KeyRound className="h-4 w-4" />Change password</button>
                <button role="menuitem" className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-risk-crit hover:bg-red-50"
                  onClick={async () => { await signOut(); toast.info("Signed out"); navigate("/login"); }}><LogOut className="h-4 w-4" />Sign out</button>
              </div>
            )}
          </div>
        </header>
        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6 lg:px-8"><Outlet /></main>
      </div>
      <ChangePasswordModal open={pwOpen} onClose={() => setPwOpen(false)} />
    </div>
  );
}
