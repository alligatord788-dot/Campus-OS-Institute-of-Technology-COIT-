"use client";
import { useRef, useState } from "react";
import { Upload } from "lucide-react";
import { api, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, Field, Loading, Meter, PageHead, Tabs } from "@/components/ui";

function Analysis({ r }: { r: Json }) {
  const a = r.analysis;
  const s = a.suggestions;
  const parts: [string, number, number][] = [["Sections", a.breakdown.sections, 25], ["Role keywords", a.breakdown.keywords, 25], ["Measurable impact", a.breakdown.impact, 20], ["Action verbs", a.breakdown.action_verbs, 15], ["Length", a.breakdown.length, 15]];
  return (
    <div className="stack">
      <div className="grid g3">
        <Card title="ATS score" actions={<span className="small muted">{r.filename}</span>}>
          <div className="mono" style={{ fontSize: 44, lineHeight: "52px", color: r.ats_score >= 70 ? "var(--success)" : r.ats_score >= 50 ? "var(--warning)" : "var(--danger)" }}>{r.ats_score}<span className="muted" style={{ fontSize: 18 }}>/100</span></div>
          <div className="stack tight" style={{ marginTop: 10 }}>
            {parts.map(([k, v, m]) => <div key={k} className="small"><div className="row between"><span>{k}</span><span className="mono">{v}/{m}</span></div><Meter value={v} max={m} /></div>)}
          </div>
        </Card>
        <Card className="span2" title={`Keywords${a.target_role ? ` for ${a.target_role}` : ""}`}>
          <div className="stack">
            <div><span className="label">Found</span><div className="row" style={{ marginTop: 4 }}>{(a.keywords_found.length ? a.keywords_found : a.skills).map((k: string) => <span key={k} className="chip ok">{k}</span>)}</div></div>
            {a.keywords_missing.length ? <div><span className="label">Missing</span><div className="row" style={{ marginTop: 4 }}>{a.keywords_missing.map((k: string) => <span key={k} className="chip watch">{k}</span>)}</div></div> : null}
            <div className="small muted">{a.stats.words} words · {a.stats.bullets} bullets · {a.stats.quantified_bullets} with numbers · {a.stats.weak_phrases} weak phrases</div>
          </div>
        </Card>
      </div>
      <Card title="Suggested rewrites" actions={<AiMeta ai={a.ai} />}>
        <p className="text-2">{s.summary}</p>
        {s.rewrites.length ? (
          <ul className="list">{s.rewrites.map((w: Json, i: number) => (
            <li key={i} className="stack tight">
              <span className="small muted" style={{ textDecoration: "line-through" }}>{w.before}</span>
              <span>{w.after}</span><span className="small muted">{w.why}</span>
            </li>))}</ul>
        ) : null}
        {s.missing_keywords_tips.length ? <><h3 style={{ margin: "12px 0 6px", fontSize: 15 }}>Keyword tips</h3><ul className="plain small">{s.missing_keywords_tips.map((t: string) => <li key={t}>{t}</li>)}</ul></> : null}
        <p className="small muted" style={{ marginTop: 10 }}>Placeholders like [X%] are deliberate — fill them with your real numbers. Never add skills you have not used.</p>
      </Card>
    </div>
  );
}

const lines = (s: string) => s.split("\n").map((x) => x.trim()).filter(Boolean);

export default function Resume() {
  const { data: prof } = useApi<Json>("/api/student/profile");
  const { data: hist, reload } = useApi<Json>("/api/student/resumes");
  const { busy, run } = useAsync();
  const [mode, setMode] = useState<"upload" | "build">("upload");
  const [role, setRole] = useState("");
  const [cur, setCur] = useState<Json>(null);
  const [built, setBuilt] = useState("");
  const [b, setB] = useState({ phone: "", link: "", experience: "", projects: "", achievements: "" });
  const file = useRef<HTMLInputElement>(null);
  const shown = cur ?? hist?.resumes?.[0];

  const upload = async (f: File) => {
    const fd = new FormData();
    fd.append("file", f);
    if (role) fd.append("target_role", role);
    const r = await run(() => api("/api/student/resume", { method: "POST", body: fd }), "Resume analysed");
    if (r) { setCur(r); reload(); }
  };
  const build = async () => {
    const r = await run(() => post("/api/student/resume/build", { target_role: role || null, phone: b.phone || null, link: b.link || null,
      experience: lines(b.experience), projects: lines(b.projects), achievements: lines(b.achievements) }), "Resume built and scored");
    if (r) { setCur(r); setBuilt(r.text); reload(); }
  };

  return (
    <>
      <PageHead title="Resume & ATS" sub="Score against a target role, get rewrite suggestions, or build a clean single-column resume." />
      <Card>
        <div className="stack">
          <div className="row between">
            <Tabs value={mode} onChange={setMode} items={[{ value: "upload", label: "Analyse my resume" }, { value: "build", label: "Build with Campus OS" }]} />
            <Field label="Target role"><select className="input" value={role} onChange={(e) => setRole(e.target.value)} style={{ minWidth: 260 }}>
              <option value="">General (no role)</option>{prof?.role_options?.map((r: Json) => <option key={r.id} value={r.id}>{r.title}</option>)}</select></Field>
          </div>
          {mode === "upload" ? (
            <div className="row">
              <input ref={file} type="file" accept=".pdf,.docx,.txt" className="sr-only" onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])} />
              <button className="btn primary" disabled={busy} onClick={() => file.current?.click()} type="button"><Upload size={16} />{busy ? "Analysing…" : "Upload PDF, DOCX or TXT"}</button>
              <span className="small muted">Up to 2 MB. Text-based PDFs only; scanned images can't be read.</span>
            </div>
          ) : (
            <div className="stack">
              <div className="grid g2">
                <Field label="Phone (optional)"><input className="input" value={b.phone} onChange={(e) => setB({ ...b, phone: e.target.value })} /></Field>
                <Field label="LinkedIn / GitHub (optional)"><input className="input" value={b.link} onChange={(e) => setB({ ...b, link: e.target.value })} /></Field>
              </div>
              <Field label="Experience — one line each"><textarea className="input" value={b.experience} onChange={(e) => setB({ ...b, experience: e.target.value })} placeholder="Summer intern, process plant — analysed 12 relief valves and…" /></Field>
              <Field label="Projects — one line each"><textarea className="input" value={b.projects} onChange={(e) => setB({ ...b, projects: e.target.value })} placeholder="Built a Python model of a shell-and-tube heat exchanger that…" /></Field>
              <Field label="Achievements — one line each"><textarea className="input" value={b.achievements} onChange={(e) => setB({ ...b, achievements: e.target.value })} /></Field>
              <p className="small muted">Name, email, education and skills come from your profile.</p>
              <div className="row"><button className="btn primary" disabled={busy} onClick={build} type="button">Build and score</button></div>
              {built ? <Field label="Your resume text (copy into any template)"><textarea className="input mono" readOnly value={built} style={{ minHeight: 220, fontSize: 13 }} /></Field> : null}
            </div>
          )}
        </div>
      </Card>
      {!hist ? <Loading /> : shown ? <Analysis r={shown} /> : <Card><Empty title="No resume yet" line="Upload one or build one to get your ATS score." /></Card>}
    </>
  );
}
