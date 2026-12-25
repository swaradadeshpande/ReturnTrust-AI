import { api } from "./client";
import type { AuditPage } from "@/types/api";

export interface AuditFilters { event_type?: string; actor?: string; case_id?: string; search?: string; limit?: number; offset?: number }
export const getAudit = async (f: AuditFilters = {}) =>
  (await api.get<AuditPage>("/api/audit", { params: Object.fromEntries(Object.entries(f).filter(([, v]) => v !== "" && v != null)) })).data;
