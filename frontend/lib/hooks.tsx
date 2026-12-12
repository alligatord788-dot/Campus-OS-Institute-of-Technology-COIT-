"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { api, type Json } from "./api";

export function useApi<T = Json>(path: string | null, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<{ status: number; message: string } | null>(null);
  const [loading, setLoading] = useState<boolean>(!!path);
  const seq = useRef(0);
  const load = useCallback(async () => {
    if (!path) return;
    const n = ++seq.current;
    setLoading(true);
    try {
      const d = await api<T>(path);
      if (n === seq.current) { setData(d); setError(null); }
    } catch (e: unknown) {
      const err = e as { status?: number; message?: string };
      if (n === seq.current) setError({ status: err.status ?? 0, message: err.message ?? "Failed to load" });
    } finally {
      if (n === seq.current) setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, ...deps]);
  useEffect(() => { load(); }, [load]);
  return { data, error, loading, reload: load, setData };
}

type Toast = { id: number; text: string; kind: "ok" | "error" };
const ToastCtx = createContext<(text: string, kind?: "ok" | "error") => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<Toast[]>([]);
  const push = useCallback((text: string, kind: "ok" | "error" = "ok") => {
    const id = Date.now() + Math.random();
    setItems((x) => [...x.slice(-2), { id, text, kind }]);
    setTimeout(() => setItems((x) => x.filter((t) => t.id !== id)), 4000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => <div key={t.id} className={`toast ${t.kind === "error" ? "error" : ""}`}>{t.text}</div>)}
      </div>
    </ToastCtx.Provider>
  );
}

export type Me = { user_id: number; name: string; email: string; role: "student" | "faculty" | "admin"; profile_id: number; is_demo: boolean;
  demo_mode: boolean; department?: string; department_code?: string; roll_no?: string; batch?: number; semester?: number; designation?: string;
  lab?: string | null; title?: string };
const MeCtx = createContext<{ me: Me | null; refresh: () => void }>({ me: null, refresh: () => {} });
export const useMe = () => useContext(MeCtx);

export function MeProvider({ children }: { children: ReactNode }) {
  const { data, reload } = useApi<Me>("/api/auth/me");
  return <MeCtx.Provider value={{ me: data, refresh: reload }}>{children}</MeCtx.Provider>;
}

/** Page context shared with the Copilot so answers can refer to what is on screen. */
const PageCtx = createContext<{ page: Json; setPage: (p: Json) => void }>({ page: {}, setPage: () => {} });
export const usePageContext = () => useContext(PageCtx);
export function PageProvider({ children }: { children: ReactNode }) {
  const [page, setPage] = useState<Json>({});
  return <PageCtx.Provider value={{ page, setPage }}>{children}</PageCtx.Provider>;
}

export function useAsync() {
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const run = useCallback(async <T,>(fn: () => Promise<T>, ok?: string): Promise<T | undefined> => {
    setBusy(true);
    try {
      const r = await fn();
      if (ok) toast(ok);
      return r;
    } catch (e: unknown) {
      toast((e as Error).message || "Something went wrong", "error");
      return undefined;
    } finally {
      setBusy(false);
    }
  }, [toast]);
  return { busy, run };
}
