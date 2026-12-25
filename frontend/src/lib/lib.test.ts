import { AxiosError } from "axios";
import { describe, expect, it } from "vitest";
import { errorMessage } from "./errors";
import { formatINR, formatPct, humanize, parseTs, timeAgo } from "./format";
import { DECISION_META, levelFromScore } from "./risk";
import { passwordRules } from "./validation";
import { toPayload, returnSchema, EMPTY_RETURN } from "@/forms/returnSchema";

const axiosErr = (status: number, data: unknown) =>
  new AxiosError("x", "ERR", undefined, undefined, { status, data, statusText: "", headers: {}, config: {} as never });

describe("errorMessage", () => {
  it("uses the FastAPI detail string", () => expect(errorMessage(axiosErr(400, { detail: "invalid reviewer_decision: X" }))).toBe("invalid reviewer_decision: X"));
  it("formats 422 validation arrays readably", () =>
    expect(errorMessage(axiosErr(422, { detail: [{ loc: ["body", "order_value"], msg: "must be > 0" }] }))).toBe("order_value: must be > 0"));
  it("explains a 403", () => expect(errorMessage(axiosErr(403, {}))).toMatch(/permission/i));
  it("explains a 429", () => expect(errorMessage(axiosErr(429, {}))).toMatch(/too many/i));
  it("explains an unreachable server", () => expect(errorMessage(new AxiosError("Network Error"))).toMatch(/can't reach the server/i));
  it("hides raw 500 details", () => expect(errorMessage(axiosErr(500, { detail: undefined }))).toMatch(/server hit an error/i));
});

describe("format helpers", () => {
  it("formats rupees and percentages", () => { expect(formatINR(1234567)).toContain("12,34,567"); expect(formatPct(0.4712)).toBe("47.1%"); expect(formatINR(null)).toBe("—"); });
  it("treats naive API timestamps as UTC", () => expect(parseTs("2026-12-24T06:00:00")?.toISOString()).toBe("2026-12-24T06:00:00.000Z"));
  it("keeps explicit offsets", () => expect(parseTs("2026-12-24T06:00:00+05:30")?.toISOString()).toBe("2026-12-24T00:30:00.000Z"));
  it("timeAgo", () => { const now = Date.parse("2026-12-24T06:10:00Z"); expect(timeAgo("2026-12-24T06:00:00", now)).toBe("10 min ago"); expect(timeAgo(null)).toBe("never"); });
  it("humanize", () => expect(humanize("REQUIRE_INSPECTION_PROOF")).toBe("Require inspection proof"));
});

describe("risk bands (mirror the backend policy)", () => {
  it.each([[5, "low"], [11.9, "low"], [12, "medium"], [49.9, "medium"], [50, "high"], [74.9, "high"], [75, "critical"], [100, "critical"]])(
    "score %s → %s", (s, lvl) => expect(levelFromScore(s as number)).toBe(lvl));
  it("every decision has a label", () => expect(Object.keys(DECISION_META)).toHaveLength(4));
});

describe("password rules (same as the backend)", () => {
  it.each(["short1A", "alllowercase1", "ALLUPPERCASE1", "NoDigitsHere"])("rejects %s", (p) => expect(passwordRules.safeParse(p).success).toBe(false));
  it("accepts a strong password", () => expect(passwordRules.safeParse("Good-Passw0rd").success).toBe(true));
});

describe("return form schema", () => {
  const valid = { ...EMPTY_RETURN };
  it("accepts the defaults", () => expect(returnSchema.safeParse(valid).success).toBe(true));
  it.each([["order_value", -1], ["order_value", 0], ["return_ratio_30d", 1.5], ["days_to_return", -1], ["device_id_user_count", 0], ["account_age_days", 1.5]])(
    "rejects %s=%s", (k, v) => expect(returnSchema.safeParse({ ...valid, [k]: v }).success).toBe(false));
  it("rejects a category the model has never seen", () => expect(returnSchema.safeParse({ ...valid, product_category: "Spaceships" }).success).toBe(false));
  it("omits blank optional ids from the payload", () => {
    const p = toPayload(returnSchema.parse(valid));
    expect("customer_id" in p).toBe(false); expect("device_id" in p).toBe(false);
    expect(toPayload(returnSchema.parse({ ...valid, customer_id: "CUST-1" })).customer_id).toBe("CUST-1");
    expect("customer_id" in toPayload(returnSchema.parse({ ...valid, customer_id: "CUST-1" }), false)).toBe(false);
  });
});
