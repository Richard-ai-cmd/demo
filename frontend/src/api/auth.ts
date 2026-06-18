import { apiFetch } from "./client";

export type User = { id: string; email: string; display_name: string };
export type TokenResponse = { access_token: string; token_type: string };

export function login(email: string, password: string) {
  return apiFetch<TokenResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password })
  });
}

export function register(email: string, password: string, display_name: string) {
  return apiFetch<User>("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password, display_name })
  });
}

export function me() {
  return apiFetch<User>("/api/auth/me");
}

export function logout() {
  return apiFetch<{ message: string }>("/api/auth/logout", { method: "POST" });
}
