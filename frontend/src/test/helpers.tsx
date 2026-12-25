import type { ReactElement } from "react";
import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "@/context/AuthContext";
import { ToastProvider } from "@/context/ToastContext";

export function renderApp(ui: ReactElement, route = "/") {
  return render(<MemoryRouter initialEntries={[route]}><ToastProvider><AuthProvider>{ui}</AuthProvider></ToastProvider></MemoryRouter>);
}
export const makeUser = (role: "ADMIN" | "RISK_ANALYST" | "REVIEWER", permissions: string[]) => ({
  id: 1, email: `${role.toLowerCase()}@x.test`, full_name: "Test User", role, role_label: role, is_active: true,
  created_at: "2026-01-01T00:00:00", last_login_at: null, permissions,
});
