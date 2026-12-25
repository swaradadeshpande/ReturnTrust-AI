import { z } from "zod";
import type { ReturnRequestInput } from "@/types/api";
import { CITIES, CITY_TIERS, PAYMENT_MODES, PRODUCT_CATEGORIES, RETURN_REASONS } from "@/lib/constants";

const num = (label: string) => z.number({ error: `${label} must be a number` });

/** Ranges match the backend's ReturnRequestIn constraints (schemas.py). The server remains the authority. */
export const returnSchema = z.object({
  customer_id: z.string().trim().max(64, "Max 64 characters").optional(),
  device_id: z.string().trim().max(64, "Max 64 characters").optional(),
  account_age_days: num("Account age").int("Whole days only").min(0, "Can't be negative").max(20000, "Too large"),
  city_tier: z.enum(CITY_TIERS as [string, ...string[]], { error: "Choose a city tier" }),
  city: z.enum(CITIES as [string, ...string[]], { error: "Choose a city" }),
  pincode: z.string().trim().min(1, "Enter a pincode").max(12, "Max 12 characters"),
  payment_mode: z.enum(PAYMENT_MODES as [string, ...string[]], { error: "Choose a payment mode" }),
  product_category: z.enum(PRODUCT_CATEGORIES as [string, ...string[]], { error: "Choose a category" }),
  order_value: num("Order value").gt(0, "Must be greater than 0").max(10_000_000, "Too large"),
  days_to_return: num("Days to return").int("Whole days only").min(0, "Can't be negative").max(365, "Max 365"),
  return_reason: z.enum(RETURN_REASONS as [string, ...string[]], { error: "Choose a reason" }),
  return_ratio_30d: num("Return ratio").min(0, "0 to 1").max(1, "0 to 1"),
  cod_to_prepaid_ratio: num("COD ratio").min(0, "0 to 1").max(1, "0 to 1"),
  device_id_user_count: num("Accounts on device").int("Whole number").min(1, "At least 1").max(1000, "Max 1000"),
  category_risk_score: num("Category risk").min(0, "0 to 1").max(1, "0 to 1"),
  zip_code_fraud_rate: num("Pincode fraud rate").min(0, "0 to 1").max(1, "0 to 1"),
});
export type ReturnFormValues = z.infer<typeof returnSchema>;

export const EMPTY_RETURN: Partial<ReturnFormValues> = {
  customer_id: "", device_id: "", city_tier: "Tier-1", city: "Mumbai", payment_mode: "UPI", product_category: "Apparel",
  return_reason: "Changed Mind", days_to_return: 3, device_id_user_count: 1, return_ratio_30d: 0.1, cod_to_prepaid_ratio: 0.2,
  category_risk_score: 0.4, zip_code_fraud_rate: 0.05, account_age_days: 365, order_value: 2000, pincode: "400001",
};

/** Form values → API payload: blank optional ids are omitted so the backend generates/looks them up. */
export function toPayload(v: ReturnFormValues, includeIds = true): ReturnRequestInput {
  const { customer_id, device_id, ...rest } = v;
  const out: ReturnRequestInput = { ...rest };
  if (includeIds) {
    if (customer_id) out.customer_id = customer_id;
    if (device_id) out.device_id = device_id;
  }
  return out;
}
export const fromPayload = (p: ReturnRequestInput): Partial<ReturnFormValues> => ({ ...EMPTY_RETURN, ...p, customer_id: p.customer_id ?? "", device_id: p.device_id ?? "" } as Partial<ReturnFormValues>);
