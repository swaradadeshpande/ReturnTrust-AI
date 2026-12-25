import { api } from "./client";
import type { CalibrationInfo, DashboardData, Financial, ModelInfo, Monitoring, Overview } from "@/types/api";

export const getOverview = async () => (await api.get<Overview>("/api/analytics/overview")).data;
export const getDashboard = async (days = 30) => (await api.get<DashboardData>("/api/analytics/dashboard", { params: { days } })).data;
export const getFinancial = async () => (await api.get<Financial>("/api/analytics/financial")).data;
export const getCalibration = async () => (await api.get<CalibrationInfo>("/api/analytics/model")).data;
export const getMonitoring = async () => (await api.get<Monitoring>("/api/analytics/monitoring")).data;
export const getModelInfo = async () => (await api.get<ModelInfo>("/api/model/info")).data;
