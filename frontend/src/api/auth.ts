import { api } from "./client";
import type { Me, TokenResponse } from "@/types/api";

export async function login(email: string, password: string): Promise<TokenResponse> {
  // The backend uses the OAuth2 password flow: form-encoded, field named "username".
  const body = new URLSearchParams({ username: email, password });
  const { data } = await api.post<TokenResponse>("/api/auth/login", body, {
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
  });
  return data;
}
export const fetchMe = async () => (await api.get<Me>("/api/auth/me")).data;
export const logout = async () => { await api.post("/api/auth/logout"); };
export const changePassword = async (current_password: string, new_password: string) =>
  (await api.post("/api/auth/change-password", { current_password, new_password })).data;
