import { api } from "./client";
import type { NetworkOverview, RelatedAccounts } from "@/types/api";

export const getNetwork = async () => (await api.get<NetworkOverview>("/api/network")).data;
export const getRelatedAccounts = async (customerId: string) =>
  (await api.get<RelatedAccounts>(`/api/network/${encodeURIComponent(customerId)}`)).data;
