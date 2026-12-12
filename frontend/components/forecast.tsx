"use client";
import type { Json } from "@/lib/api";
import { BandChip } from "./ui";

/** Risk card: predicted score, band and top factors as plain sentences (DESIGN_SYSTEM §6). */
export function FactorList({ factors }: { factors: Json[] }) {
  if (!factors?.length) return <p className="small muted">No factors yet — the forecast will sharpen as assessments are recorded.</p>;
  return (
    <ul className="list">
      {factors.map((f: Json) => {
        const up = f.impact >= 0;
        return (
          <li key={f.feature} className="row" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
            <span className={`chip ${up ? "ok" : "risk"}`} style={{ flex: "none" }}>{up ? "+" : "−"}{Math.abs(f.impact).toFixed(1)}</span>
            <span className="small">
              <strong>{f.label}</strong> is <span className="mono">{f.value}{f.unit}</span> vs class average <span className="mono">{f.reference}{f.unit}</span>
              {" — "}{up ? "lifts" : "lowers"} the forecast by {Math.abs(f.impact).toFixed(1)} points.
            </span>
          </li>
        );
      })}
    </ul>
  );
}

export function ForecastBlock({ f, compact }: { f: Json; compact?: boolean }) {
  if (!f) return <p className="small muted">Forecast unavailable.</p>;
  return (
    <div className="stack tight">
      <div className="row">
        <span className="mono" style={{ fontSize: compact ? 20 : 28 }}>{f.predicted_pct.toFixed(1)}%</span>
        <BandChip band={f.band} />
        <span className="small muted">predicted final · {f.model_kind === "full" ? "full model" : "early model"} · {Math.round((f.coverage ?? 0) * 100)}% of course assessed</span>
      </div>
      {!compact ? <FactorList factors={f.factors} /> : null}
    </div>
  );
}
