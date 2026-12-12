"use client";
import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, ErrorState, Field, Loading, PageHead } from "@/components/ui";

function Quiz({ path, onDone }: { path: Json; onDone: () => void }) {
  const [ans, setAns] = useState<number[]>(path.quiz.map(() => -1));
  const [res, setRes] = useState<Json>(null);
  const { busy, run } = useAsync();
  const submit = async () => { const r = await run(() => post(`/api/student/learning/${path.path_id}/quiz`, { answers: ans })); if (r) { setRes(r); onDone(); } };
  return (
    <div className="stack">
      {path.quiz.map((q: Json, i: number) => (
        <fieldset key={i} className="stack tight" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend style={{ fontWeight: 600, marginBottom: 6 }}>{i + 1}. {q.question}</legend>
          {q.options.map((o: string, j: number) => {
            const right = res && j === q.answer_index;
            const wrong = res && ans[i] === j && j !== q.answer_index;
            return (
              <label key={j} className="row small" style={{ flexWrap: "nowrap", padding: "4px 8px", borderRadius: 8, background: right ? "var(--success-soft)" : wrong ? "var(--danger-soft)" : undefined }}>
                <input type="radio" name={`q${path.path_id}-${i}`} checked={ans[i] === j} disabled={!!res} onChange={() => setAns(ans.map((a, k) => (k === i ? j : a)))} />{o}
              </label>
            );
          })}
          {res && q.explanation ? <span className="small muted">{q.explanation}</span> : null}
        </fieldset>
      ))}
      {res ? <div className="notice ok">You scored <strong className="mono">{res.score_pct}%</strong> ({res.correct}/{res.total}). Rating now <span className="mono">{Math.round(res.rating)}</span>.</div>
        : <div className="row"><button className="btn primary" disabled={busy || ans.includes(-1)} onClick={submit} type="button">Submit quiz</button></div>}
    </div>
  );
}

export default function Learning() {
  const { data, error, reload } = useApi<Json>("/api/student/learning");
  const { data: acad } = useApi<Json>("/api/student/academics");
  const { data: car } = useApi<Json>("/api/student/careers");
  const { busy, run } = useAsync();
  const [course, setCourse] = useState("");
  const [role, setRole] = useState("");
  const [open, setOpen] = useState<number | null>(null);
  if (error) return <ErrorState error={error} />;

  const short = async () => { if (await run(() => post("/api/student/learning/short", { offering_id: Number(course) }), "Short plan created")) reload(); };
  const long = async () => { if (await run(() => post("/api/student/learning/long", { role_id: role }), "Learning path created")) reload(); };
  const weak = acad?.current?.filter((c: Json) => c.forecast && c.forecast.band !== "on_track") ?? [];

  return (
    <>
      <PageHead title="Learning paths" sub="Short sprints for a weak course or an opening, and longer roadmaps for a target role." />
      <div className="grid g2">
        <Card title="Short term: revise a course">
          <div className="stack">
            {weak.length ? <p className="small text-2">Suggested: {weak.map((c: Json) => `${c.code} (forecast ${c.forecast.predicted_pct}%)`).join(", ")}</p> : null}
            <div className="row" style={{ flexWrap: "nowrap" }}>
              <select className="input" value={course} onChange={(e) => setCourse(e.target.value)} aria-label="Course">
                <option value="">Choose a course…</option>{acad?.current?.map((c: Json) => <option key={c.offering_id} value={c.offering_id}>{c.code} · {c.title}</option>)}</select>
              <button className="btn primary" disabled={busy || !course} onClick={short} type="button">Create plan + quiz</button>
            </div>
          </div>
        </Card>
        <Card title="Long term: prepare for a role">
          <div className="row" style={{ flexWrap: "nowrap" }}>
            <select className="input" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Role">
              <option value="">Choose a role…</option>{car?.roles?.map((r: Json) => <option key={r.role_id} value={r.role_id}>{r.title} ({r.fit_pct}% fit)</option>)}</select>
            <button className="btn primary" disabled={busy || !role} onClick={long} type="button">Create 8-week path</button>
          </div>
        </Card>
      </div>
      {!data ? <Loading /> : data.paths.length === 0 ? <Card><Empty title="No plans yet" line="Create a short plan for a course or a long path for a role." /></Card> : (
        data.paths.map((p: Json, idx: number) => {
          const expanded = open === p.path_id || (open === null && idx === 0);
          return (
            <Card key={p.path_id} title={<div><h3>{p.title}</h3><span className="small muted">{p.horizon === "short" ? "Short term" : "Long term"} · {fmt.date(p.created_at)}{p.best_quiz !== null && p.best_quiz !== undefined ? ` · best quiz ${p.best_quiz}%` : ""}</span></div>}
              actions={<><AiMeta ai={p.ai} /><button className="btn sm ghost" onClick={() => setOpen(expanded ? -1 : p.path_id)} type="button">{expanded ? "Hide" : "Open"}</button></>}>
              <p className="text-2">{p.summary}</p>
              {expanded ? (
                <div className="stack" style={{ marginTop: 12 }}>
                  <ol className="list" style={{ paddingLeft: 0 }}>
                    {p.items.map((it: Json, i: number) => (
                      <li key={i} className="stack tight">
                        <strong>{it.title}</strong>
                        <ul className="plain small">{it.tasks.map((t: string) => <li key={t}>{t}</li>)}</ul>
                        {it.resources?.length ? <div className="row small">{it.resources.map((r: Json) => (
                          <a key={r.url} className="chip outline" href={r.url} target="_blank" rel="noopener noreferrer"><ExternalLink size={12} />{r.title}{r.hours ? ` · ${r.hours}h` : ""}</a>))}</div> : null}
                      </li>
                    ))}
                  </ol>
                  {p.quiz?.length ? <Field label="Check your understanding"><Quiz path={p} onDone={reload} /></Field> : null}
                </div>
              ) : null}
            </Card>
          );
        })
      )}
    </>
  );
}
