import type { SocialProvider } from "../api/auth";
import { request } from "../api/request";

/** The signed-in person's Google and GitHub connections (spec social-sign-in). */
export interface SocialConnection { provider: SocialProvider; available: boolean; connected: boolean; email: string; can_disconnect: boolean }

const base = "/api/auth/v1/social/connections/";
export const getConnections = (token: string) => request<{ results: SocialConnection[] }>(base, token);
export const startConnection = (token: string, provider: SocialProvider) => request<{ redirect: string }>(`${base}${provider}/`, token, { method: "POST" });
export const removeConnection = (token: string, provider: SocialProvider) => request<void>(`${base}${provider}/`, token, { method: "DELETE" });
