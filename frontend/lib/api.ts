// Same-origin API client. /api/* is rewritten to FastAPI by next.config.ts; the session is an httpOnly cookie.
/* eslint-disable @typescript-eslint/no-explicit-any */
export type Json = any;

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function humanise(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    const d = detail[0] as { loc?: unknown[]; msg?: string };
    const field = Array.isArray(d.loc) ? String(d.loc[d.loc.length - 1]) : "";
    return `${field ? field.replace(/_/g, " ") + ": " : ""}${(d.msg || "invalid value").replace(/^Value error, /, "")}`;
  }
  if (status >= 500) return "Something went wrong on the server. Please try again.";
  return "Request failed";
}

export async function api<T = Json>(path: string, init: RequestInit & { json?: unknown } = {}): Promise<T> {
  const { json, headers, ...rest } = init;
  const res = await fetch(path, {
    credentials: "same-origin",
    ...rest,
    headers: { ...(json !== undefined ? { "Content-Type": "application/json" } : {}), ...(headers || {}) },
    body: json !== undefined ? JSON.stringify(json) : rest.body,
  });
  if (res.status === 401 && typeof window !== "undefined" && !path.startsWith("/api/auth/login") && !path.startsWith("/api/auth/demo") && !path.startsWith("/api/auth/sign-in")) {
    // Clear a stale cookie first; otherwise the route guard would bounce us straight back here.
    await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" }).catch(() => null);
    window.location.href = `/login?next=${encodeURIComponent(window.location.pathname)}`;
    throw new ApiError(401, "Please sign in again");
  }
  const type = res.headers.get("content-type") || "";
  const body = type.includes("application/json") ? await res.json().catch(() => null) : null;
  if (!res.ok) throw new ApiError(res.status, humanise(body?.detail, res.status));
  return body as T;
}

export const post = <T = Json>(path: string, json?: unknown) => api<T>(path, { method: "POST", json: json ?? {} });
export const patch = <T = Json>(path: string, json: unknown) => api<T>(path, { method: "PATCH", json });
export const put = <T = Json>(path: string, json: unknown) => api<T>(path, { method: "PUT", json });
export const del = <T = Json>(path: string) => api<T>(path, { method: "DELETE" });

export function uid(): string {
  return typeof crypto !== "undefined" && "randomUUID" in crypto ? crypto.randomUUID().replace(/-/g, "") : String(Date.now()) + Math.random().toString(16).slice(2);
}

export const fmt = {
  pct: (v: number | null | undefined, d = 1) => (v === null || v === undefined ? "—" : `${Number(v).toFixed(d)}%`),
  num: (v: number | null | undefined, d = 0) => (v === null || v === undefined ? "—" : Number(v).toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d })),
  inr: (v: number | null | undefined) => (v === null || v === undefined ? "—" : "₹" + Math.round(Number(v)).toLocaleString("en-IN")),
  date: (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" }) : "—"),
  dt: (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "—"),
  title: (s: string | null | undefined) => (s ? s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()) : "—"),
};
