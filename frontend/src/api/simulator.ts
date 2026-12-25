import { api } from "./client";
import type { PolicySimulation, ReturnRequestInput, ScoreResult } from "@/types/api";

export const simulatePolicy = async (p: { threshold?: number; customer_ltv_loss?: number; manual_review_cost?: number }) =>
  (await api.get<PolicySimulation>("/api/simulator/policy", { params: p })).data;
/** Scores a hypothetical return; nothing is saved. */
export const whatIf = async (payload: ReturnRequestInput) =>
  (await api.post<ScoreResult>("/api/simulator/whatif", payload)).data;
