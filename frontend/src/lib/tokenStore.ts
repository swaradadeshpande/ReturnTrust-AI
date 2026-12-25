/**
 * Where the JWT lives. localStorage survives a refresh but is readable by any
 * script on the page (XSS) — documented as a known trade-off in the README.
 * Falls back to memory when storage is unavailable (private mode, tests).
 */
const KEY = "returntrust.token";
let memory: string | null = null;

export const tokenStore = {
  get(): string | null {
    try { return window.localStorage.getItem(KEY) ?? memory; } catch { return memory; }
  },
  set(token: string) {
    memory = token;
    try { window.localStorage.setItem(KEY, token); } catch { /* ignore */ }
  },
  clear() {
    memory = null;
    try { window.localStorage.removeItem(KEY); } catch { /* ignore */ }
  },
};
