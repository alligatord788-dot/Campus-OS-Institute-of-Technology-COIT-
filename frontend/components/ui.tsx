"use client";
import type { ReactNode } from "react";
import { AlertTriangle, Info, Sparkles } from "lucide-react";

export function PageHead({ title, sub, actions }: { title: string; sub?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="page-head">
      <div>
        <h1>{title}</h1>
        {sub ? <p className="sub">{sub}</p> : null}
      </div>
      {actions ? <div className="row">{actions}</div> : null}
    </div>
  );
}

export function Card({ title, actions, children, className = "", id }: { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; id?: string }) {
  return (
    <section className={`card ${className}`} id={id}>
      {title || actions ? (
        <div className="card-head">
          {typeof title === "string" ? <h3>{title}</h3> : title}
          {actions ? <div className="row">{actions}</div> : null}
        </div>
      ) : null}
      {children}
    </section>
  );
}

export function Stat({ label, value, hint, tone }: { label: string; value: ReactNode; hint?: ReactNode; tone?: "accent" | "danger" | "ok" }) {
  const color = tone === "accent" ? "var(--accent)" : tone === "danger" ? "var(--danger)" : tone === "ok" ? "var(--success)" : undefined;
  return (
    <div className="card stat pad-s">
      <span className="label">{label}</span>
      <div className="value" style={{ color }}>{value}</div>
      {hint ? <div className="hint">{hint}</div> : null}
    </div>
  );
}

const BAND: Record<string, { cls: string; text: string }> = {
  at_risk: { cls: "risk", text: "High risk" },
  watch: { cls: "watch", text: "Watch" },
  on_track: { cls: "ok", text: "On track" },
};
export function BandChip({ band }: { band?: string | null }) {
  if (!band) return <span className="chip">No forecast</span>;
  const b = BAND[band] || { cls: "", text: band };
  return <span className={`chip ${b.cls}`}><span className="dot" aria-hidden />{b.text}</span>;
}

const STATUS: Record<string, string> = {
  paid: "ok", verified: "ok", success: "ok", accepted: "ok", approved: "ok", open: "ok", published: "ok", waived: "ok",
  pending: "watch", pending_verification: "watch", submitted: "watch", applied: "info", shortlisted: "primary", interview: "primary",
  partially_waived: "info", draft: "", overdue: "risk", failed: "risk", rejected: "risk", withdrawn: "", closed: "",
};
export function StatusChip({ status }: { status?: string | null }) {
  if (!status) return null;
  return <span className={`chip ${STATUS[status] ?? ""}`}>{status.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase())}</span>;
}

export function Meter({ value, max = 100, tone }: { value: number | null | undefined; max?: number; tone?: "accent" | "warn" | "danger" }) {
  const pct = Math.max(0, Math.min(100, ((value ?? 0) / max) * 100));
  return <div className={`meter ${tone ?? ""}`} role="meter" aria-valuenow={value ?? 0} aria-valuemin={0} aria-valuemax={max}><i style={{ width: `${pct}%` }} /></div>;
}

export function Empty({ title, line, action }: { title: string; line?: string; action?: ReactNode }) {
  return (
    <div className="empty">
      <h3>{title}</h3>
      {line ? <p className="muted">{line}</p> : null}
      {action}
    </div>
  );
}

export function Loading({ rows = 3 }: { rows?: number }) {
  return (
    <div className="stack" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }).map((_, i) => <div key={i} className="skeleton" style={{ height: i === 0 ? 28 : 64 }} />)}
    </div>
  );
}

export function ErrorState({ error, notFound }: { error: { status: number; message: string }; notFound?: string }) {
  if (error.status === 404 && notFound) {
    return <div className="card"><Empty title={notFound} line="It may not exist, or it isn't part of your access." /></div>;
  }
  return <div className="notice danger"><AlertTriangle size={18} aria-hidden /> <span>{error.message}</span></div>;
}

export function Notice({ children, tone = "info" }: { children: ReactNode; tone?: "info" | "warn" | "danger" | "ok" }) {
  return <div className={`notice ${tone === "info" ? "" : tone}`}><Info size={18} aria-hidden style={{ flex: "none", marginTop: 2 }} /><div>{children}</div></div>;
}

/** Shows which provider answered, and flags answers that came from the offline fallback. */
export function AiMeta({ ai }: { ai?: { provider?: string; model?: string; degraded?: boolean; cache_hit?: boolean; cached?: boolean } | null }) {
  if (!ai) return null;
  if (ai.degraded) return <span className="chip watch" title="All AI providers were unavailable, so a rule-based backup answered.">Backup answer</span>;
  return <span className="chip outline" title={ai.model}><Sparkles size={12} aria-hidden />{ai.provider}{ai.cache_hit || ai.cached ? " · cached" : ""}</span>;
}

export function Tabs<T extends string>({ value, onChange, items }: { value: T; onChange: (v: T) => void; items: { value: T; label: ReactNode }[] }) {
  return (
    <div className="tabs" role="tablist">
      {items.map((it) => (
        <button key={it.value} role="tab" aria-selected={value === it.value} onClick={() => onChange(it.value)} type="button">{it.label}</button>
      ))}
    </div>
  );
}

export function Field({ label, children, error, hint }: { label: string; children: ReactNode; error?: string; hint?: string }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint ? <small className="muted">{hint}</small> : null}
      {error ? <small className="err">{error}</small> : null}
    </label>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  return (
    <div className="modal-back" onClick={onClose} role="presentation">
      <div className="modal" role="dialog" aria-modal="true" aria-label={title} onClick={(e) => e.stopPropagation()}
           onKeyDown={(e) => { if (e.key === "Escape") onClose(); }}>
        <div className="row between"><h3>{title}</h3><button className="btn ghost sm" onClick={onClose} type="button">Close</button></div>
        {children}
      </div>
    </div>
  );
}

export function RankPill({ rating, rank, tier, href }: { rating: number; rank: string; tier: string; href?: string }) {
  const inner = (<><span className="rank dot" data-tier={tier} aria-hidden /><span className="rank" data-tier={tier}>{rank}</span><span className="mono">{Math.round(rating)}</span></>);
  return href ? <a className="pill" href={href} title="Campus score: open your progress">{inner}</a> : <span className="pill">{inner}</span>;
}

export function Bars({ data, max }: { data: { label: string; value: number; tone?: string }[]; max?: number }) {
  const m = max ?? Math.max(1, ...data.map((d) => d.value));
  return (
    <div className="stack tight">
      {data.map((d) => (
        <div key={d.label} className="row" style={{ flexWrap: "nowrap" }}>
          <span className="small" style={{ width: 120, flex: "none", overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={d.label}>{d.label}</span>
          <div className="meter" style={{ flex: 1 }}><i style={{ width: `${(d.value / m) * 100}%`, background: d.tone }} /></div>
          <span className="mono small" style={{ width: 44, textAlign: "right" }}>{d.value}</span>
        </div>
      ))}
    </div>
  );
}
