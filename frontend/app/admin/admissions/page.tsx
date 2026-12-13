"use client";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { AdmissionResults } from "@/components/admission";
import { Card, Field, Loading, PageHead, Stat, Tabs } from "@/components/ui";

const tip = { background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10 };

function Evaluator() {
  const [exam, setExam] = useState<"main" | "advanced" | "neet">("main");
  const [rank, setRank] = useState("12000");
  const [cat, setCat] = useState("OPEN");
  const [res, setRes] = useState<Json>(null);
  const [busy, setBusy] = useState(false);
  const run = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true);
    try {
      setRes(await api(exam === "neet" ? `/api/public/admissions/neet?rank=${rank}&category=${encodeURIComponent(cat)}`
        : `/api/public/admissions/jee?rank=${rank}&category=${encodeURIComponent(cat)}&exam=${exam}&explain=true`));
    } finally { setBusy(false); }
  };
  return (
    <div className="stack">
      <form className="card row" onSubmit={run} style={{ alignItems: "flex-end" }}>
        <Tabs value={exam} onChange={(v) => { setExam(v); setRes(null); }} items={[{ value: "main", label: "JEE Main" }, { value: "advanced", label: "JEE Advanced" }, { value: "neet", label: "NEET" }]} />
        <Field label="Rank"><input className="input mono" style={{ width: 140 }} value={rank} onChange={(e) => setRank(e.target.value.replace(/\D/g, ""))} /></Field>
        <Field label="Category"><select className="input" style={{ width: 160 }} value={cat} onChange={(e) => setCat(e.target.value)}>
          {(exam === "neet" ? ["OPEN", "OBC", "EWS", "SC", "ST"] : ["OPEN", "EWS", "OBC-NCL", "SC", "ST"]).map((c) => <option key={c}>{c}</option>)}</select></Field>
        <button className="btn primary" disabled={busy || !rank} type="submit">{busy ? "Evaluating…" : "Evaluate applicant"}</button>
      </form>
      {res ? <AdmissionResults res={res} neet={exam === "neet"} /> : null}
    </div>
  );
}

function Analytics() {
  const { data: peers } = useApi<Json>("/api/admin/admissions/peers");
  const [peer, setPeer] = useState("National Institute of Technology, Tiruchirappalli");
  const { data } = useApi<Json>(`/api/admin/admissions/analytics?peer=${encodeURIComponent(peer)}`, [peer]);
  if (!data) return <Loading />;
  return (
    <div className="stack">
      <div className="grid g3">
        <Stat label="Applicants this cycle" value={data.applicants} hint="Sample applicant pool" />
        <Stat label="Categories" value={Object.keys(data.by_category).length} hint={Object.entries(data.by_category).map(([k, v]) => `${k} ${v}`).join(" · ")} />
        <Field label="Benchmark against peer institute">
          <select className="input" value={peer} onChange={(e) => setPeer(e.target.value)}>{peers?.peers?.map((p: string) => <option key={p}>{p}</option>)}</select>
        </Field>
      </div>
      <div className="grid g2">
        <Card title="Applicant ranks (JEE Main CRL)">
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
        <Card title="Branch outlook vs peer cut-offs">
          <table className="t compact">
            <thead><tr><th>Branch</th><th className="num">Interested</th><th className="num">Peer OPEN cut-off</th><th className="num">Would clear peer cut-off</th></tr></thead>
            <tbody>{Object.entries(data.branches).map(([d, b]) => { const x = b as Json; return (
              <tr key={d}><td><strong>{d}</strong> <span className="small muted">{x.branch}</span></td><td className="num">{x.interested}</td>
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
  const [tab, setTab] = useState<"evaluate" | "batch">("evaluate");
  return (
    <>
      <PageHead title="Admission assistant" sub="Built on official JoSAA (2024–2026) and MCC (2024–2025) closing ranks. Guidance, not a prediction of allotment." />
      <Tabs value={tab} onChange={setTab} items={[{ value: "evaluate", label: "Evaluate an applicant" }, { value: "batch", label: "Batch analytics" }]} />
      {tab === "evaluate" ? <Evaluator /> : <Analytics />}
    </>
  );
}
