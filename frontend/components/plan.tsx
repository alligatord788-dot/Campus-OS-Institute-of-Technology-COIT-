"use client";
import { useState } from "react";
import { ExternalLink } from "lucide-react";
import { post, type Json } from "@/lib/api";
import { useAsync } from "@/lib/hooks";

export function Quiz({ path, onDone }: { path: Json; onDone?: () => void }) {
  const [ans, setAns] = useState<number[]>(path.quiz.map(() => -1));
  const [quizResult, setQuizResult] = useState<Json>(null);
  const { busy, run } = useAsync();
  const submit = async () => { const r = await run(() => post(`/api/student/learning/${path.path_id}/quiz`, { answers: ans })); if (r) { setQuizResult(r); onDone?.(); } };
  return (
    <div className="stack">
      {path.quiz.map((q: Json, i: number) => (
        <fieldset key={i} className="stack tight" style={{ border: 0, padding: 0, margin: 0 }}>
          <legend style={{ fontWeight: 700, marginBottom: 6 }}>{i + 1}. {q.question}</legend>
          {q.options.map((o: string, j: number) => {
            const right = quizResult && j === q.answer_index;
            const wrong = quizResult && ans[i] === j && j !== q.answer_index;
            return (
              <label key={j} className="row small" style={{ flexWrap: "nowrap", padding: "5px 8px", borderRadius: 8, background: right ? "var(--success-soft)" : wrong ? "var(--danger-soft)" : undefined }}>
                <input type="radio" name={`q${path.path_id}-${i}`} checked={ans[i] === j} disabled={!!quizResult} onChange={() => setAns(ans.map((a, k) => (k === i ? j : a)))} />{o}
              </label>
            );
          })}
          {quizResult && q.explanation ? <span className="small muted">{q.explanation}</span> : null}
        </fieldset>
      ))}
      {quizResult ? <div className="notice ok">You scored <strong>{quizResult.score_pct}%</strong> ({quizResult.correct} of {quizResult.total}). Every attempt adds to your study streak.</div>
        : <div className="row"><button className="btn primary" disabled={busy || ans.includes(-1)} onClick={submit} type="button">Check my answers</button></div>}
    </div>
  );
}

export function PlanSteps({ items }: { items: Json[] }) {
  const [done, setDone] = useState<Record<string, boolean>>({});
  return (
    <ol className="steps">
      {items.map((it: Json, i: number) => (
        <li key={i}>
          <span className="step-no serif">{i + 1}</span>
          <div className="stack tight" style={{ minWidth: 0 }}>
            <strong>{it.title}</strong>
            <ul className="tasks">
              {it.tasks.map((t: string) => {
                const k = `${i}:${t}`;
                return (
                  <li key={t}><label className="row small" style={{ flexWrap: "nowrap", alignItems: "flex-start" }}>
                    <input type="checkbox" checked={!!done[k]} onChange={(e) => setDone({ ...done, [k]: e.target.checked })} style={{ marginTop: 4 }} />
                    <span style={{ textDecoration: done[k] ? "line-through" : undefined, color: done[k] ? "var(--text-muted)" : undefined }}>{t}</span>
                  </label></li>
                );
              })}
            </ul>
            {it.resources?.length ? <div className="row small">{it.resources.map((r: Json) => (
              <a key={r.url} className="chip outline" href={r.url} target="_blank" rel="noopener noreferrer"><ExternalLink size={12} />{r.title}{r.hours ? ` · ${r.hours}h` : ""}</a>))}</div> : null}
          </div>
        </li>
      ))}
    </ol>
  );
}
