"use client";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, Field, Loading, Meter, PageHead, Stat, Tabs } from "@/components/ui";

const tip = { background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10 };
const BUCKET: Record<string, { cls: string; text: string }> = { Safe: { cls: "ok", text: "Likely" }, Target: { cls: "watch", text: "Possible" }, Reach: { cls: "risk", text: "Unlikely" } };

function Evaluator() {
  const { data: opts } = useApi<Json>("/api/public/admissions/campus/options");
  const [rank, setRank] = useState("6500");
  const [cat, setCat] = useState("OPEN");
  const [gender, setGender] = useState("Gender-Neutral");
  const [candidateChances, setCandidateChances] = useState<Json>(null);
  const [busy, setBusy] = useState(false);
  const run = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true);
    try { setCandidateChances(await api(`/api/public/admissions/campus?rank=${rank}&category=${encodeURIComponent(cat)}&gender=${encodeURIComponent(gender)}`)); }
    finally { setBusy(false); }
  };
  return (
    <div className="stack">
      <form className="card row" onSubmit={run} style={{ alignItems: "flex-end" }}>
        <Field label="JEE (Advanced) category rank"><input className="input" style={{ width: 170 }} inputMode="numeric" value={rank} onChange={(e) => setRank(e.target.value.replace(/\D/g, ""))} /></Field>
        <Field label="Category"><select className="input" style={{ width: 170 }} value={cat} onChange={(e) => setCat(e.target.value)}>
          {(opts?.categories ?? ["OPEN"]).map((c: string) => <option key={c}>{c}</option>)}</select></Field>
        <Field label="Seat pool"><select className="input" style={{ width: 210 }} value={gender} onChange={(e) => setGender(e.target.value)}>
          <option value="Gender-Neutral">Gender-neutral</option><option value="Female-only (including Supernumerary)">Female-only</option></select></Field>
        <button className="btn primary" disabled={busy || !rank} type="submit">{busy ? "Checking…" : "Check this candidate"}</button>
      </form>
      {candidateChances ? (
        <Card className="flush" title={`Rank ${fmt.num(candidateChances.rank)} · ${candidateChances.category}`}>
          <table className="t">
            <thead><tr><th>Programme</th><th className="num">Seats</th><th className="num">Expected closing</th><th>Chance</th><th /></tr></thead>
            <tbody>{candidateChances.programs.map((p: Json) => (
              <tr key={p.code}><td><strong>B.Tech {p.branch}</strong><div className="small muted">{p.history.map((h: Json) => `${h.year}: ${fmt.num(h.closing)}`).join(" · ")}</div></td>
                <td className="num">{p.seats}</td><td className="num">{fmt.num(p.expected_closing)}</td>
                <td style={{ minWidth: 160 }}><Meter value={p.probability * 100} tone={p.bucket === "Reach" ? "danger" : p.bucket === "Target" ? "warn" : undefined} /></td>
                <td><span className={`chip ${BUCKET[p.bucket].cls}`}>{BUCKET[p.bucket].text} · {Math.round(p.probability * 100)}%</span></td></tr>))}</tbody>
          </table>
          <p className="small muted" style={{ padding: "10px 16px" }}>{candidateChances.note}</p>
        </Card>
      ) : null}
    </div>
  );
}

function Analytics() {
  const { data } = useApi<Json>("/api/admin/admissions/analytics");
  if (!data) return <Loading />;
  return (
    <div className="stack">
      <div className="grid g3">
        <Stat label="Applicants this cycle" value={data.applicants} hint="Sample applicant pool" />
        <Stat label="Categories" value={Object.keys(data.by_category).length} hint={Object.entries(data.by_category).map(([k, v]) => `${k} ${v}`).join(" · ")} />
        <Stat label="Seats" value={Object.values(data.branches).reduce((s: number, b) => s + (b as Json).seats, 0)} hint="Across four B.Tech programmes" />
      </div>
      <div className="grid g2">
        <Card title="Applicant ranks (JEE Advanced, category rank)">
          <div style={{ height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={data.rank_histogram} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis dataKey="range" tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <YAxis allowDecimals={false} tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <Tooltip contentStyle={tip} cursor={{ fill: "var(--primary-soft)" }} />
                <Bar dataKey="count" fill="var(--info)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
        <Card title="Programme outlook">
          <table className="t compact">
            <thead><tr><th>Programme</th><th className="num">Seats</th><th className="num">Interested</th><th className="num">OPEN closing</th><th className="num">Likely to qualify</th></tr></thead>
            <tbody>{Object.entries(data.branches).map(([d, b]) => { const x = b as Json; return (
              <tr key={d}><td><strong>{d}</strong> <span className="small muted">{x.branch}</span></td><td className="num">{x.seats}</td><td className="num">{x.interested}</td>
                <td className="num">{x.expected_cutoffs.OPEN ? fmt.num(x.expected_cutoffs.OPEN) : "—"}</td><td className="num">{x.expected_admits}</td></tr>); })}</tbody>
          </table>
          <p className="small muted" style={{ marginTop: 8 }}>{data.note}</p>
        </Card>
      </div>
      <p className="small muted">{data.note_data}</p>
    </div>
  );
}

export default function Admissions() {
  const [tab, setTab] = useState<"evaluate" | "batch">("batch");
  return (
    <>
      <PageHead title="Admissions" sub="B.Tech admission through JEE (Advanced) and JoSAA, measured against this institute's own closing ranks from the last three years." />
      <Tabs value={tab} onChange={setTab} items={[{ value: "batch", label: "This cycle's applicants" }, { value: "evaluate", label: "Check a candidate" }]} />
      {tab === "evaluate" ? <Evaluator /> : <Analytics />}
    </>
  );
}
