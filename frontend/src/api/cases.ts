import { api } from "./client";
import type { CaseDetail, CaseRow, Outcome, ReviewerDecision } from "@/types/api";

export const listCases = async (params: { status?: string; limit?: number } = {}) =>
  (await api.get<CaseRow[]>("/api/cases", { params: Object.fromEntries(Object.entries(params).filter(([, v]) => v)) })).data;
export const getCase = async (id: string) => (await api.get<CaseDetail>(`/api/cases/${encodeURIComponent(id)}`)).data;
export const assignCase = async (id: string, assignee_email: string) =>
  (await api.post(`/api/cases/${encodeURIComponent(id)}/assign`, { assignee_email })).data;

export const submitReview = async (id: string, reviewer_decision: ReviewerDecision, reviewer_notes?: string) =>
  (await api.post<{ case_id: string; new_status: string; reviewer_decision: string }>(
    `/api/review/${encodeURIComponent(id)}`, { reviewer_decision, reviewer_notes: reviewer_notes || null })).data;
export const submitFeedback = async (id: string, actual_outcome: Outcome) =>
  (await api.post(`/api/review/${encodeURIComponent(id)}/feedback`, { actual_outcome })).data;
