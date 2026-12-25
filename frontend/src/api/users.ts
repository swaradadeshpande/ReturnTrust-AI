import { api } from "./client";
import type { Role, RoleInfo, User } from "@/types/api";

export const listUsers = async () => (await api.get<User[]>("/api/users")).data;
export const listRoles = async () => (await api.get<RoleInfo[]>("/api/users/roles")).data;
export const createUser = async (p: { email: string; full_name: string; password: string; role: Role }) =>
  (await api.post<User>("/api/users", p)).data;
export const updateUser = async (id: number, p: { full_name?: string; role?: Role; is_active?: boolean }) =>
  (await api.patch<User>(`/api/users/${id}`, p)).data;
export const resetPassword = async (id: number, new_password: string) =>
  (await api.post(`/api/users/${id}/reset-password`, { new_password })).data;
