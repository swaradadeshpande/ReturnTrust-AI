/**
 * End-to-end workflow through the REAL frontend service modules against a LIVE backend + PostgreSQL.
 *
 *   VITE_API_URL=http://localhost:8000 npm run test:integration
 *
 * Needs the three seeded accounts (python -m scripts.bootstrap). Password: E2E_PASSWORD (default: ChangeMe!123).
 * It creates real rows (one return, one case) in whatever database the backend points at.
 */
import { afterAll, describe, expect, it } from "vitest";
import axios from "axios";
import { analyticsApi, auditApi, authApi, casesApi, customersApi, returnsApi, setTokenProvider, simulatorApi, usersApi, apiBaseUrl } from "@/api";
import type { Me } from "@/types/api";

const PASSWORD = process.env.E2E_PASSWORD ?? "ChangeMe!123";
let token: string | null = null;
setTokenProvider(() => token);

async function loginAs(email: string): Promise<Me> {
  token = null;
  const res = await authApi.login(email, PASSWORD);
  token = res.access_token;
  return res.user;
}

describe("backend reachable", () => {
  it("answers the health check", async () => {
    const h = await axios.get(`${apiBaseUrl}/api/health`);
    expect(h.data.status).toBe("ok");
    expect(h.data.database).toBe("up");
  });
});

describe("12-step workflow (frontend service layer → FastAPI → XGBoost/SHAP → PostgreSQL)", () => {
  const customerId = `CUST-E2E-${Date.now()}`;
  let caseId = "";
  let returnId = "";
  let analyst: Me, reviewer: Me;
  let dashBefore = 0;
  const log: string[] = [];

  afterAll(() => console.log("\n" + log.join("\n")));

  it("1. user logs in (and /me returns backend-defined permissions)", async () => {
    analyst = await loginAs("analyst@returntrust.ai");
    expect(analyst.role).toBe("RISK_ANALYST");
    const me = await authApi.fetchMe();
    expect(me.permissions).toContain("returns:score");
    expect(me.permissions).not.toContain("users:manage");
    log.push("✓ 1  login + permissions");
    dashBefore = (await analyticsApi.getDashboard(30)).total_scored;
  });

  it("2-6. submits a return → scored by XGBoost → SHAP drivers → decision", async () => {
    const sample = await returnsApi.getSampleReturn("abuse");
    expect("_source_label" in sample).toBe(false);          // UI hint stripped before posting
    const r = await returnsApi.scoreReturn({ ...sample, customer_id: customerId, device_id: `DEV-${customerId}` });
    expect(r.risk_score).toBeGreaterThanOrEqual(0);
    expect(r.risk_score).toBeLessThanOrEqual(100);
    expect(["APPROVE_RETURN", "REQUIRE_INSPECTION_PROOF", "DISABLE_COD", "REJECT_RETURN"]).toContain(r.decision);
    expect(r.top_risk_drivers.length).toBeGreaterThanOrEqual(3);
    expect(r.top_risk_drivers[0]).toHaveProperty("shap_contribution");
    expect(r.model_version).toBeTruthy();
    expect(r.case_id).toBeTruthy();
    caseId = r.case_id!; returnId = r.return_id ?? "";
    log.push(`✓ 2-6 scored: risk ${r.risk_score} → ${r.decision} (${r.top_risk_drivers.length} SHAP drivers, case ${caseId})`);
  });

  it("2b. server-side validation rejects a bad payload with a readable 422", async () => {
    const sample = await returnsApi.getSampleReturn("legit");
    await expect(returnsApi.scoreReturn({ ...sample, order_value: -5 })).rejects.toMatchObject({ response: { status: 422 } });
  });

  it("7. the case exists and carries SHAP, intervention and customer history", async () => {
    const d = await casesApi.getCase(caseId);
    expect(d.case_summary.customer_id).toBe(customerId);
    expect(d.shap_drivers.length).toBeGreaterThanOrEqual(3);
    expect(d.intervention.intervention).toBeTruthy();
    expect(d.customer_timeline.some((t) => t.case_id === caseId)).toBe(true);
    const listed = await casesApi.listCases({ limit: 500 });
    expect(listed.some((c) => c.case_id === caseId)).toBe(true);
    const ret = await returnsApi.listReturns({ customer_id: customerId });
    expect(ret.total).toBe(1);
    returnId = returnId || ret.items[0].return_id;
    expect((await returnsApi.getReturn(returnId)).case_id).toBe(caseId);
    log.push("✓ 7  case created and retrievable (case, list, return detail)");
  });

  it("8. a reviewer investigates: claims the case, reads profile, patterns and timeline", async () => {
    reviewer = await loginAs("reviewer@returntrust.ai");
    expect(reviewer.role).toBe("REVIEWER");
    await casesApi.assignCase(caseId, reviewer.email);
    const d = await casesApi.getCase(caseId);
    expect(d.case_summary.assigned_reviewer).toBe(reviewer.email);
    const profile = await customersApi.getCustomer(customerId);
    expect(profile.total_returns_observed).toBe(1);
    expect((await customersApi.getCustomerTimeline(customerId)).timeline).toHaveLength(1);
    expect((await customersApi.getPatterns(customerId)).patterns).toBeInstanceOf(Array);
    log.push("✓ 8  reviewer claimed + investigated");
  });

  it("9-11. reviewer records a decision → saved in PostgreSQL → audit logged", async () => {
    const r = await casesApi.submitReview(caseId, "MARK_CONFIRMED_ABUSE", "E2E: device and ratios look coordinated");
    expect(r.new_status).toBe("RESOLVED");
    const d = await casesApi.getCase(caseId);
    expect(d.case_summary.status).toBe("RESOLVED");
    expect(d.human_decisions).toHaveLength(1);
    expect(d.human_decisions[0]).toMatchObject({ reviewer: reviewer.email, decision: "MARK_CONFIRMED_ABUSE" });
    await casesApi.submitFeedback(caseId, "CONFIRMED_ABUSE");
    expect((await casesApi.getCase(caseId)).feedback?.actual_outcome).toBe("CONFIRMED_ABUSE");

    // audit logs are admin/analyst-only: read them as the analyst
    await loginAs("analyst@returntrust.ai");
    const audit = await auditApi.getAudit({ case_id: caseId, limit: 100 });
    const types = audit.events.map((e) => e.event_type);
    expect(types).toEqual(expect.arrayContaining(["CASE_CREATED", "MODEL_SCORED", "CASE_ASSIGNED", "REVIEWER_DECISION", "FEEDBACK_RECORDED"]));
    expect(audit.events.find((e) => e.event_type === "REVIEWER_DECISION")?.actor).toBe(reviewer.email);
    log.push(`✓ 9-11 decision saved + audit events: ${[...new Set(types)].join(", ")}`);
  });

  it("12. the dashboard reflects the new return and the resolved case", async () => {
    await loginAs("reviewer@returntrust.ai");
    const dash = await analyticsApi.getDashboard(30);
    expect(dash.total_scored).toBe(dashBefore + 1);
    expect(dash.case_status_counts.find((s) => s.status === "RESOLVED")?.count).toBeGreaterThanOrEqual(1);
    expect(dash.top_open_cases.some((c) => c.case_id === caseId)).toBe(false);
    const ov = await analyticsApi.getOverview();
    expect(ov.confirmed_abuse_count).toBeGreaterThanOrEqual(1);
    log.push(`✓ 12 dashboard total_scored ${dashBefore} → ${dash.total_scored}; case no longer in open list`);
  });
});

describe("permissions are enforced by the API (not just hidden in the UI)", () => {
  it("reviewer is forbidden from audit, users and the simulators", async () => {
    await loginAs("reviewer@returntrust.ai");
    await expect(auditApi.getAudit()).rejects.toMatchObject({ response: { status: 403 } });
    await expect(usersApi.listUsers()).rejects.toMatchObject({ response: { status: 403 } });
    await expect(simulatorApi.simulatePolicy({ threshold: 0.2 })).rejects.toMatchObject({ response: { status: 403 } });
    const sample = { account_age_days: 1, city_tier: "Tier-1", city: "Delhi", pincode: "110001", payment_mode: "UPI", product_category: "Home", order_value: 100, days_to_return: 1, return_reason: "Changed Mind", return_ratio_30d: 0, cod_to_prepaid_ratio: 0, device_id_user_count: 1, category_risk_score: 0.3, zip_code_fraud_rate: 0.01 };
    await expect(returnsApi.scoreReturn(sample)).rejects.toMatchObject({ response: { status: 403 } });
  });
  it("analyst can simulate but cannot manage users; admin can list users", async () => {
    await loginAs("analyst@returntrust.ai");
    expect((await simulatorApi.simulatePolicy({ threshold: 0.2 })).confusion_matrix).toBeDefined();
    await expect(usersApi.listUsers()).rejects.toMatchObject({ response: { status: 403 } });
    await loginAs("admin@returntrust.ai");
    expect((await usersApi.listUsers()).length).toBeGreaterThanOrEqual(3);
  });
  it("what-if scores without saving anything", async () => {
    await loginAs("analyst@returntrust.ai");
    const before = (await returnsApi.listReturns({ limit: 1 })).total;
    const r = await simulatorApi.whatIf(await returnsApi.getSampleReturn("abuse"));
    expect(r.case_id).toBeUndefined();
    expect((await returnsApi.listReturns({ limit: 1 })).total).toBe(before);
  });
  it("no token → 401; wrong password → 401", async () => {
    token = null;
    await expect(casesApi.listCases()).rejects.toMatchObject({ response: { status: 401 } });
    await expect(authApi.login("admin@returntrust.ai", "wrong-password")).rejects.toMatchObject({ response: { status: 401 } });
  });
});
