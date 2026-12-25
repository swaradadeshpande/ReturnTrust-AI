import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi, setUnauthorizedHandler } from "@/api";
import { tokenStore } from "@/lib/tokenStore";
import type { Me, Permission } from "@/types/api";

interface AuthState {
  user: Me | null;
  /** true while we're validating a stored token on first load */
  initializing: boolean;
  signIn: (email: string, password: string) => Promise<Me>;
  signOut: () => Promise<void>;
  /** Permission strings come from the backend (/api/auth/me) — the UI never encodes role logic itself. */
  can: (p: Permission) => boolean;
  sessionExpired: boolean;
}
const Ctx = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<Me | null>(null);
  const [initializing, setInitializing] = useState(() => !!tokenStore.get());
  const [sessionExpired, setSessionExpired] = useState(false);

  // Restore the session from a stored token.
  useEffect(() => {
    if (!tokenStore.get()) return;
    let cancelled = false;
    authApi.fetchMe()
      .then((me) => { if (!cancelled) setUser(me); })
      .catch(() => tokenStore.clear())
      .finally(() => { if (!cancelled) setInitializing(false); });
    return () => { cancelled = true; };
  }, []);

  // Any 401 after login means the token expired or the account was disabled.
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (tokenStore.get()) { tokenStore.clear(); setUser(null); setSessionExpired(true); }
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  const signIn = useCallback(async (email: string, password: string) => {
    const res = await authApi.login(email, password);
    tokenStore.set(res.access_token);
    setSessionExpired(false);
    setUser(res.user);
    return res.user;
  }, []);

  const signOut = useCallback(async () => {
    try { await authApi.logout(); } catch { /* the token is dropped locally regardless */ }
    tokenStore.clear();
    setUser(null);
  }, []);

  const value = useMemo<AuthState>(() => ({
    user, initializing, signIn, signOut, sessionExpired,
    can: (p) => !!user?.permissions.includes(p),
  }), [user, initializing, signIn, signOut, sessionExpired]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth must be used inside <AuthProvider>");
  return c;
}
