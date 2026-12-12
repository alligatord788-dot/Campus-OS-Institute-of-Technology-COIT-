"use client";
import { useState } from "react";
import { Zap } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, ErrorState, Loading, Notice, PageHead, Stat } from "@/components/ui";

export default function Reliability() {
  const { data, error, setData, reload } = useApi<Json>("/api/admin/llm/status");
  const { busy, run } = useAsync();
  const [probe, setProbe] = useState<Json>(null);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const chaos = async (provider: string, disabled: boolean) => {
    const r = await run(() => post("/api/admin/llm/chaos", { provider, disabled }), `${provider} ${disabled ? "switched off" : "back on"}`);
    if (r) setData(r);
  };
  const test = async () => { const r = await run(() => post("/api/admin/llm/probe")); if (r) { setProbe(r); reload(); } };
  const configured = data.chain.filter((p: Json) => p.configured);

  return (
    <>
      <PageHead title="AI reliability" sub="Every AI feature goes through one router: provider chain, key rotation with cool-downs, schema validation with one repair retry, a response cache and a rule-based fallback."
        actions={<button className="btn primary" onClick={test} disabled={busy} type="button"><Zap size={16} />Send test request</button>} />
      {configured.length === 0 ? <Notice tone="warn">No provider keys are configured, so every AI feature is answering from its offline fallback. Add keys to <span className="mono">backend/.env</span> to enable live models.</Notice> : null}
      <div className="grid g4">
        <Stat label="Providers configured" value={`${configured.length}/${data.chain.length}`} />
        <Stat label="Cache hit rate" value={data.cache_hit_rate === null ? "—" : fmt.pct(data.cache_hit_rate * 100)} hint={`${data.cache_hits}/${data.cache_lookups} lookups`} />
        <Stat label="Fallback answers" value={data.fallbacks} hint="Since the server started" />
        <Stat label="Calls" value={data.chain.reduce((s: number, p: Json) => s + p.calls, 0)} />
      </div>
      {probe ? (
        <Card title="Last test request" actions={<AiMeta ai={probe} />}>
          <ol className="small" style={{ margin: 0, paddingLeft: 18 }}>
            {probe.attempts.length ? probe.attempts.map((a: Json, i: number) => <li key={i}><span className="mono">{a.provider}</span> · {a.model} · <span className={a.status === "ok" ? "" : "err"}>{a.status}</span> · <span className="mono">{a.latency_ms} ms</span></li>)
              : <li>No provider was available; the fallback answered in <span className="mono">{probe.latency_ms} ms</span>.</li>}
          </ol>
        </Card>
      ) : null}
      <Card title="Provider chain (in order)" className="flush">
        <table className="t">
          <thead><tr><th>#</th><th>Provider</th><th>Models</th><th className="num">Keys</th><th>Status</th><th className="num">Calls / OK / Fail</th><th className="num">p50</th><th>Chaos switch</th></tr></thead>
          <tbody>{data.chain.map((p: Json, i: number) => {
            const state = !p.configured ? ["", "Not configured"] : p.chaos_disabled ? ["risk", "Switched off"] : p.all_keys_disabled ? ["risk", "Keys rejected"]
              : p.cooldown_s ? ["watch", `Cooling down ${p.cooldown_s}s`] : ["ok", "Ready"];
            return (
              <tr key={p.provider}>
                <td className="mono">{i + 1}</td><td><strong>{p.provider}</strong></td><td className="small mono">{p.models.join(", ") || "—"}</td><td className="num">{p.keys}</td>
                <td><span className={`chip ${state[0]}`}><span className="dot" aria-hidden />{state[1]}</span></td>
                <td className="num">{p.calls} / {p.ok} / {p.fail}</td><td className="num">{p.p50_ms ? `${p.p50_ms} ms` : "—"}</td>
                <td><label className="row small" style={{ cursor: "pointer" }}><input type="checkbox" checked={!p.chaos_disabled} disabled={busy} onChange={(e) => chaos(p.provider, !e.target.checked)} />{p.chaos_disabled ? "Off" : "On"}</label></td>
              </tr>
            );
          })}</tbody>
        </table>
      </Card>
      <p className="small muted">Logs record only the provider name and HTTP status (for example “gemini 429 → groq”). Keys are never logged or sent to the browser.</p>
    </>
  );
}
