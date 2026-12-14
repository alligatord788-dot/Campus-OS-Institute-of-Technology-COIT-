"use client";
import { Fragment, useState } from "react";
import Link from "next/link";
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { SitePage } from "@/components/site";
import { Field, Meter } from "@/components/ui";

const BUCKET: Record<string, { cls: string; text: string }> = {
  Safe: { cls: "ok", text: "Likely" }, Target: { cls: "watch", text: "Possible" }, Reach: { cls: "risk", text: "Unlikely" },
};

const ROUTES = [
  { title: "M.Tech", exam: "GATE, through COAP", line: "Two-year programmes in all four departments. Offers follow the GATE score cut-off for each specialisation and category." },
  { title: "M.Sc", exam: "IIT JAM, through JOAPS", line: "Two-year programmes in Chemistry, Physics and Mathematics with the option to move into the PhD programme." },
  { title: "PhD", exam: "Departmental interview", line: "Admission twice a year. Candidates need a qualifying score (GATE, NET or equivalent) or an institute fellowship." },
];

export default function Admission() {
  const { data: opts } = useApi<Json>("/api/public/admissions/campus/options");
  const [rank, setRank] = useState("");
  const [category, setCategory] = useState("OPEN");
  const [gender, setGender] = useState("Gender-Neutral");
  const [chances, setChances] = useState<Json>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const check = async (e: React.FormEvent) => {
    e.preventDefault();
    const r = Number(rank);
    if (!Number.isInteger(r) || r < 1) { setErr("Enter your JEE (Advanced) category rank as a whole number"); return; }
    setBusy(true); setErr("");
    try { setChances(await api(`/api/public/admissions/campus?rank=${r}&category=${encodeURIComponent(category)}&gender=${encodeURIComponent(gender)}`)); }
    catch (e2) { setErr((e2 as Error).message); } finally { setBusy(false); }
  };

  return (
    <SitePage>
      <div className="page-intro">
        <h1>B.Tech admission chances</h1>
        <p>Enter your JEE (Advanced) rank to see how likely you are to get each of our four B.Tech programmes through JoSAA, based on
          the last three years of our closing ranks.</p>
      </div>

      <div className="adm-grid">
        <form className="signin-card" onSubmit={check} style={{ alignSelf: "start" }}>
          <Field label="JEE (Advanced) category rank" hint="Use your rank in your own category list (CRL if you are in OPEN).">
            <input className="input" inputMode="numeric" value={rank} onChange={(e) => setRank(e.target.value.replace(/[^0-9]/g, ""))} placeholder="e.g. 6500" required />
          </Field>
          <Field label="Category">
            <select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>
              {(opts?.categories ?? ["OPEN"]).map((c: string) => <option key={c}>{c}</option>)}
            </select>
          </Field>
          <Field label="Seat pool">
            <select className="input" value={gender} onChange={(e) => setGender(e.target.value)}>
              <option value="Gender-Neutral">Gender-neutral</option>
              <option value="Female-only (including Supernumerary)">Female-only (including supernumerary)</option>
            </select>
          </Field>
          {err ? <p className="err" role="alert">{err}</p> : null}
          <button className="btn primary lg" disabled={busy} type="submit">{busy ? "Checking…" : "Check my chances"}</button>
          <p className="small muted">Female candidates are considered for both pools; we show whichever gives the better chance.</p>
        </form>

        <div className="stack">
          {!chances ? (
            <div className="card">
              <h3>Our programmes</h3>
              <ul className="list" style={{ marginTop: 6 }}>
                {(opts?.programs ?? []).map((p: Json) => (
                  <li key={p.code} className="row between"><span>B.Tech {p.name}</span><span className="small muted">{p.seats} seats</span></li>
                ))}
              </ul>
            </div>
          ) : (
            <>
              <p className="text-2">Rank <strong>{fmt.num(chances.rank)}</strong> · {chances.category} · {chances.gender === "Gender-Neutral" ? "gender-neutral" : "female-only"} pool</p>
              {chances.programs.map((p: Json) => {
                const b = BUCKET[p.bucket];
                return (
                  <article key={p.code} className="card adm-card">
                    <div className="row between">
                      <div><h3>B.Tech {p.branch}</h3><p className="small muted">{p.seats} seats · {p.pool === "Gender-Neutral" ? "gender-neutral pool" : "female-only pool"}</p></div>
                      <span className={`chip ${b.cls}`}>{b.text} · {Math.round(p.probability * 100)}%</span>
                    </div>
                    <Meter value={p.probability * 100} tone={p.bucket === "Reach" ? "danger" : p.bucket === "Target" ? "warn" : undefined} />
                    <div className="adm-detail">
                      <dl className="kv small">
                        <dt>Expected closing rank this year</dt><dd className="mono">{fmt.num(p.expected_closing)}</dd>
                        {p.history.map((h: Json) => <Fragment key={h.year}><dt>{h.year} final round</dt><dd className="mono">{fmt.num(h.opening)} – {fmt.num(h.closing)}</dd></Fragment>)}
                      </dl>
                      <div style={{ height: 96 }} aria-label={`Closing rank trend for ${p.branch}`} role="img">
                        <ResponsiveContainer>
                          <LineChart data={p.history} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
                            <XAxis dataKey="year" tick={{ fontSize: 11, fill: "var(--text-muted)" }} axisLine={false} tickLine={false} />
                            <YAxis hide reversed domain={["dataMin - 400", "dataMax + 400"]} />
                            <Tooltip formatter={(v) => fmt.num(Number(v))} contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 8 }} />
                            <Line type="monotone" dataKey="closing" name="Closing rank" stroke="var(--primary)" strokeWidth={2} dot={{ r: 3 }} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </article>
                );
              })}
              <p className="small muted">{chances.note}</p>
            </>
          )}
        </div>
      </div>

      <section className="portals">
        <h2>Other ways to join</h2>
        <div className="portal-row">
          {ROUTES.map((r) => (
            <div key={r.title} className="portal" style={{ cursor: "default" }}>
              <strong className="serif">{r.title}</strong>
              <span className="small muted">{r.exam}</span>
              <span className="small text-2">{r.line}</span>
            </div>
          ))}
        </div>
        <p className="small muted" style={{ marginTop: 8 }}>Questions about admission? Read the <Link href="/calendar">academic calendar</Link> for reporting dates or check the latest <Link href="/news">news</Link>.</p>
      </section>
    </SitePage>
  );
}
