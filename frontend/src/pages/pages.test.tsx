import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Route, Routes } from "react-router-dom";
import { AxiosError } from "axios";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { renderApp, makeUser } from "@/test/helpers";
import { ProtectedRoute } from "@/routes/ProtectedRoute";
import { tokenStore } from "@/lib/tokenStore";
import LoginPage from "./LoginPage";
import { authApi } from "@/api";

vi.mock("@/api", async (orig) => {
  const real = await orig<typeof import("@/api")>();
  return { ...real, authApi: { login: vi.fn(), fetchMe: vi.fn(), logout: vi.fn(), changePassword: vi.fn() } };
});
const mocked = authApi as unknown as Record<"login" | "fetchMe" | "logout", ReturnType<typeof vi.fn>>;

const Shell = () => (
  <Routes>
    <Route path="/login" element={<LoginPage />} />
    <Route element={<ProtectedRoute />}><Route path="/" element={<p>HOME</p>} /></Route>
    <Route element={<ProtectedRoute permission="users:manage" />}><Route path="/users" element={<p>USERS PAGE</p>} /></Route>
  </Routes>
);

beforeEach(() => { vi.clearAllMocks(); tokenStore.clear(); });

describe("login page", () => {
  it("validates before calling the API", async () => {
    renderApp(<Shell />, "/login");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText(/enter an email|enter a valid email/i)).toBeInTheDocument();
    expect(screen.getByText("Enter your password")).toBeInTheDocument();
    expect(mocked.login).not.toHaveBeenCalled();
  });
  it("shows the server's message on bad credentials", async () => {
    mocked.login.mockRejectedValue(new AxiosError("x", "E", undefined, undefined, { status: 401, data: { detail: "Incorrect email or password." }, statusText: "", headers: {}, config: {} as never }));
    renderApp(<Shell />, "/login");
    await userEvent.type(screen.getByLabelText("Email"), "a@b.co"); await userEvent.type(screen.getByLabelText("Password"), "nope");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
  });
  it("stores the token and lands on the app after a successful login", async () => {
    mocked.login.mockResolvedValue({ access_token: "tok123", token_type: "bearer", expires_in: 1, user: makeUser("ADMIN", ["users:manage"]) });
    renderApp(<Shell />, "/login");
    await userEvent.type(screen.getByLabelText("Email"), "admin@x.test"); await userEvent.type(screen.getByLabelText("Password"), "Whatever1");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("HOME")).toBeInTheDocument();
    expect(tokenStore.get()).toBe("tok123");
    expect(mocked.login).toHaveBeenCalledWith("admin@x.test", "Whatever1");
  });
  it("demo account chips fill the email", async () => {
    renderApp(<Shell />, "/login");
    await userEvent.click(screen.getByRole("button", { name: "Reviewer" }));
    expect(screen.getByLabelText("Email")).toHaveValue("reviewer@returntrust.ai");
  });
});

describe("route protection", () => {
  it("redirects anonymous visitors to /login", async () => {
    renderApp(<Shell />, "/");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });
  it("restores a session from a stored token and enforces permissions", async () => {
    tokenStore.set("stored");
    mocked.fetchMe.mockResolvedValue(makeUser("REVIEWER", ["cases:read"]));
    renderApp(<Shell />, "/users");
    expect(await screen.findByText("Access denied")).toBeInTheDocument();
    expect(screen.queryByText("USERS PAGE")).not.toBeInTheDocument();
  });
  it("lets a permitted user through", async () => {
    tokenStore.set("stored");
    mocked.fetchMe.mockResolvedValue(makeUser("ADMIN", ["users:manage"]));
    renderApp(<Shell />, "/users");
    expect(await screen.findByText("USERS PAGE")).toBeInTheDocument();
  });
  it("drops an invalid stored token and asks to sign in", async () => {
    tokenStore.set("garbage");
    mocked.fetchMe.mockRejectedValue(new Error("401"));
    renderApp(<Shell />, "/");
    await waitFor(() => expect(screen.getByRole("heading", { name: "Sign in" })).toBeInTheDocument());
    expect(tokenStore.get()).toBeNull();
  });
});
