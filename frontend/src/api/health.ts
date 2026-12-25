import { api } from "./client";
import type { HealthStatus } from "@/types/api";
export const getHealth = async () => (await api.get<HealthStatus>("/api/health")).data;
