import axios from "axios";
import { tokenStore } from "@/lib/tokenStore";

const baseURL = (import.meta.env.VITE_API_URL as string | undefined)?.replace(/\/$/, "") || "http://localhost:8000";

export const api = axios.create({ baseURL, timeout: 30_000 });

// Hook other layers (AuthContext) can register to react to an expired/invalid token.
let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: (() => void) | null) => { onUnauthorized = fn; };

let getToken: () => string | null = () => tokenStore.get();
/** Lets the Node integration test supply a token without a browser. */
export const setTokenProvider = (fn: () => string | null) => { getToken = fn; };

api.interceptors.request.use((config) => {
  const token = getToken();
  if (token) config.headers.set("Authorization", `Bearer ${token}`);
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error) => {
    // A 401 on anything except the login call itself means the session is gone.
    if (axios.isAxiosError(error) && error.response?.status === 401 && !error.config?.url?.includes("/api/auth/login")) {
      onUnauthorized?.();
    }
    return Promise.reject(error);
  },
);

export const apiBaseUrl = baseURL;
