import { api } from "./client";
import type { CustomerList, CustomerTimeline, PatternResult, TrustProfile } from "@/types/api";

export const listCustomers = async (p: { search?: string; limit?: number; offset?: number } = {}) =>
  (await api.get<CustomerList>("/api/customers", { params: Object.fromEntries(Object.entries(p).filter(([, v]) => v !== "" && v != null)) })).data;
export const getCustomer = async (id: string) => (await api.get<TrustProfile>(`/api/customers/${encodeURIComponent(id)}`)).data;
export const getCustomerTimeline = async (id: string) =>
  (await api.get<CustomerTimeline>(`/api/customers/${encodeURIComponent(id)}/timeline`)).data;
export const getPatterns = async (id: string) => (await api.get<PatternResult>(`/api/patterns/${encodeURIComponent(id)}`)).data;
