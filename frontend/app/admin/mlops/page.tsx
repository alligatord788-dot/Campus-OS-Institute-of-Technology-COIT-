"use client";
import { useState } from "react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Loading, Notice, PageHead, Stat, Tabs } from "@/components/ui";

function Metrics({ m }: { m: Json }) {
  return (
    <dl className="kv small">
      <dt>MAE</dt><dd className="mono">{m.mae?.toFixed(2)} pts</dd><dt>R²</dt><dd className="mono">{m.r2?.toFixed(3)}</dd>
      {m.band_accuracy !== undefined ? <><dt>Band accuracy</dt><dd className="mono">{fmt.pct(m.band_accuracy * 100)}</dd></> : null}
      {m.risk_recall !== undefined && m.risk_recall !== null ? <><dt>High-risk recall</dt><dd className="mono">{fmt.pct(m.risk_recall * 100)}</dd></> : null}
    </dl>
  );
}

export default function MLOps() {
  const { data, error, reload } = useApi<Json>("/api/admin/mlops");
  const { busy, run } = useAsync();
  const [kind, setKind] = useState<"early" | "full">("full");
  const [drift, setDrift] = useState<Json>(null);
  const [last, setLast] = useState<Json>(null);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const vs = data.versions.filter((v: Json) => v.kind === kind);
  const champ = vs.find((v: Json) => v.is_champion);
  const bench = data.versions.filter((v: Json) => v.kind === "benchmark");

  const train = async () => { const r = await run(() => post(`/api/admin/mlops/train/${kind}`), "Training finished"); if (r) { setLast(r); reload(); } };
  const rollback = async (version: string) => { if (await run(() => post("/api/admin/mlops/rollback", { version }), `Rolled back to ${version}`)) reload(); };
  const checkDrift = async () => { const r = await run(() => post("/api/admin/mlops/drift")); if (r) { setDrift(r); reload(); } };

  return (
    <>
      <PageHead title="MLOps & governance" sub="Course-outcome forecaster: frozen evaluation set, 5-fold CV model selection, champion/challenger promotion, drift checks and rollback."
        actions={<><button className="btn" onClick={checkDrift} disabled={busy} type="button">Run drift check</button><button className="btn primary" onClick={train} disabled={busy} type="button">Train challenger ({kind})</button></>} />
      <Tabs value={kind} onChange={setKind} items={[{ value: "full", label: "Full model (with internal marks)" }, { value: "early", label: "Early model (first weeks)" }]} />
      <div className="grid g4">
        <Stat label="Champion" value={<span style={{ fontSize: 16 }}>{champ?.version ?? "—"}</span>} hint={champ?.algorithm} />
        <Stat label="Champion MAE" value={champ ? champ.metrics.mae.toFixed(2) : "—"} hint="points of final %, on the frozen eval set" />
        <Stat label="High-risk recall" value={champ?.metrics.risk_recall !== undefined ? fmt.pct(champ.metrics.risk_recall * 100) : "—"} />
        <Stat label="Training rows" value={fmt.num(data.training_rows)} hint="Published grades with features" />
      </div>
      {last ? (
        <Notice tone={last.promoted ? "ok" : "info"}>Challenger <span className="mono">{last.version}</span> ({last.metrics.selected}, MAE {last.metrics.mae.toFixed(2)}) {last.promoted ? "matched or beat the champion on the frozen eval set and was promoted." : `lost to the champion (MAE ${last.metrics.champion_mae_on_same_eval}) on the frozen eval set, so the champion stays.`}</Notice>
      ) : null}
      <div className="grid g2">
        <Card title="Model registry" className="flush">
          <table className="t compact">
            <thead><tr><th>Version</th><th>Algorithm</th><th className="num">MAE</th><th className="num">R²</th><th className="num">Risk recall</th><th /></tr></thead>
            <tbody>{vs.map((v: Json) => (
              <tr key={v.version} className={v.is_champion ? "sel" : ""}><td className="mono small">{v.version}</td><td>{v.algorithm}</td><td className="num">{v.metrics.mae.toFixed(2)}</td><td className="num">{v.metrics.r2.toFixed(3)}</td>
                <td className="num">{v.metrics.risk_recall !== undefined ? fmt.pct(v.metrics.risk_recall * 100) : "—"}</td>
                <td>{v.is_champion ? <span className="chip ok">Champion</span> : <button className="btn sm ghost" disabled={busy} onClick={() => rollback(v.version)} type="button">Make champion</button>}</td></tr>))}</tbody>
          </table>
        </Card>
        <Card title="Champion details">
          {champ ? (
            <div className="stack">
              <Metrics m={champ.metrics} />
              {champ.metrics.cv ? (
                <div><span className="label">5-fold CV MAE by candidate</span>
                  <div className="row" style={{ marginTop: 6 }}>{Object.entries(champ.metrics.cv).map(([k, v]) => <span key={k} className={`chip ${k === champ.algorithm ? "primary" : "outline"}`}>{k.replace("_", " ")} <span className="mono">{(v as Json).cv_mae_mean.toFixed(2)} ± {(v as Json).cv_mae_std.toFixed(2)}</span></span>)}</div></div>
              ) : null}
              <p className="small muted">Data hash <span className="mono">{champ.data_hash.slice(0, 12)}</span> · eval-set hash <span className="mono">{champ.eval_set_hash.slice(0, 12)}</span> · bands: high risk {data.bands.at_risk}, watch {data.bands.watch}</p>
            </div>
          ) : <p className="muted">No champion yet.</p>}
        </Card>
      </div>
      <div className="grid g2">
        <Card title="Drift">
          {(drift ?? data.drift[0]) ? (() => {
            const d = drift ?? data.drift[0];
            return (
              <div className="stack">
                <div className="row">{d.any_drift ? <span className="chip risk">Drift detected</span> : <span className="chip ok">Stable</span>}<span className="small muted">vs {d.model_version}{d.created_at ? ` · ${fmt.dt(d.created_at)}` : ""}</span></div>
                <table className="t compact"><thead><tr><th>Feature</th><th className="num">PSI</th><th className="num">Mean shift</th><th /></tr></thead>
                  <tbody>{(d.features ?? []).map((f: Json) => <tr key={f.feature}><td>{f.label ?? f.feature}</td><td className="num">{f.psi?.toFixed(3)}</td><td className="num">{f.mean_shift_pct !== undefined ? `${f.mean_shift_pct.toFixed(1)}%` : "—"}</td>
                    <td>{f.flag ? <span className="chip risk">Flag</span> : <span className="chip ok">OK</span>}</td></tr>)}</tbody></table>
                <p className="small muted">Flags at PSI &gt; 0.2 or a mean shift above 15%.</p>
              </div>
            );
          })() : <p className="muted small">No drift report yet. Run a check against this term&apos;s live features.</p>}
        </Card>
        <Card title="External benchmark (UCI student performance)">
          {bench.length ? <div className="stack">{bench.map((b: Json) => <div key={b.version}><span className="small muted mono">{b.version} · {b.algorithm}</span><Metrics m={b.metrics} /></div>)}
            <p className="small muted">The same pipeline on a public dataset (Cortez &amp; Silva, UCI). Shows the method transfers beyond our synthetic history.</p></div> : <p className="muted small">Not run.</p>}
        </Card>
      </div>
    </>
  );
}
