import { api } from "./client";
import type { Decision, ReturnDetail, ReturnRequestInput, ReturnRow, SampleReturn, ScoreResult } from "@/types/api";

export interface ReturnFilters {
  decision?: Decision | ""; customer_id?: string; min_score?: number; max_score?: number;
  search?: string; limit?: number; offset?: number;
}
const clean = <T extends object>(o: T) =>
  Object.fromEntries(Object.entries(o).filter(([, v]) => v !== "" && v !== undefined && v !== null));

export async function listReturns(filters: ReturnFilters = {}) {
  const r = await api.get<ReturnRow[]>("/api/returns", { params: clean(filters) });
  return { items: r.data, total: Number(r.headers["x-total-count"] ?? r.data.length) };
}
export const getReturn = async (id: string) => (await api.get<ReturnDetail>(`/api/returns/${encodeURIComponent(id)}`)).data;
export const scoreReturn = async (payload: ReturnRequestInput) =>
  (await api.post<ScoreResult>("/api/returns/score", payload)).data;
export const getSampleReturn = async (kind: "random" | "abuse" | "legit" = "random"): Promise<ReturnRequestInput> => {
  const { data } = await api.get<SampleReturn>("/api/demo/sample-return", { params: { kind } });
  // `_source_label` is a UI hint, not part of the request schema.
  const { _source_label: _drop, ...rest } = data;
  return rest;
};
export const seedDemoData = async (n: number) => (await api.post("/api/demo/seed", null, { params: { n } })).data;
