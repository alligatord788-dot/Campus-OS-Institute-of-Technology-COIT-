"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Mic, MicOff } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, Field, Meter, PageHead } from "@/components/ui";

/* eslint-disable @typescript-eslint/no-explicit-any */
function useSpeech(onText: (t: string) => void) {
  const [on, setOn] = useState(false);
  const rec = useRef<any>(null);
  const supported = typeof window !== "undefined" && ("webkitSpeechRecognition" in window || "SpeechRecognition" in window);
  const toggle = () => {
    if (!supported) return;
    if (on) { rec.current?.stop(); setOn(false); return; }
    const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    const r = new SR();
    r.lang = "en-IN"; r.continuous = true; r.interimResults = false;
    r.onresult = (e: any) => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) onText(e.results[i][0].transcript); };
    r.onend = () => setOn(false);
    r.start(); rec.current = r; setOn(true);
  };
  return { on, toggle, supported };
}

function Interview() {
  const params = useSearchParams();
  const { data: car } = useApi<Json>("/api/student/careers");
  const { data: past, reload } = useApi<Json>("/api/student/interviews");
  const { busy, run } = useAsync();
  const [role, setRole] = useState(params.get("role") ?? "");
  const opp = params.get("opportunity");
  const [iv, setIv] = useState<Json>(null);
  const [turns, setTurns] = useState<Json[]>([]);
  const [q, setQ] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [result, setResult] = useState<Json>(null);
  const speech = useSpeech((t) => setAnswer((a) => (a ? a + " " : "") + t.trim()));
  useEffect(() => { if (!role && car?.roles?.[0]) setRole(car.roles[0].role_id); }, [car, role]);

  const start = async () => {
    const r = await run(() => post("/api/student/interview/start", opp ? { opportunity_id: Number(opp), role_id: role || null } : { role_id: role }));
    if (r) { setIv(r); setQ(r.question); setTurns([]); setResult(null); setAnswer(""); }
  };
  const send = async () => {
    if (speech.on) speech.toggle();
    const r = await run(() => post(`/api/student/interview/${iv.interview_id}/answer`, { answer }));
    if (r) { setTurns([...turns, { q, a: answer, fb: r }]); setQ(r.next_question); setAnswer(""); }
  };
  const finish = async () => { const r = await run(() => post(`/api/student/interview/${iv.interview_id}/finish`), "Interview scored"); if (r) { setResult(r); reload(); } };

  return (
    <>
      <PageHead title="Interview prep" sub="A five-question mock interview with follow-ups and a scored rubric. Speak (Chrome) or type." />
      {!iv ? (
        <Card>
          <div className="row" style={{ alignItems: "flex-end" }}>
            {opp ? <span className="chip info">For opportunity #{opp}</span> : null}
            <Field label="Role"><select className="input" value={role} onChange={(e) => setRole(e.target.value)} style={{ minWidth: 280 }}>
              {car?.roles?.map((r: Json) => <option key={r.role_id} value={r.role_id}>{r.title}</option>)}</select></Field>
            <button className="btn primary" disabled={busy || !role} onClick={start} type="button">Start interview</button>
          </div>
        </Card>
      ) : (
        <Card title={`Mock interview · ${iv.role}`} actions={<><span className="chip outline mono">{Math.min(turns.length + 1, iv.total)}/{iv.total}</span><AiMeta ai={iv.ai} /></>}>
          <div className="stack">
            {turns.map((t, i) => (
              <div key={i} className="stack tight">
                <div className="msg bot" style={{ maxWidth: "100%" }}><strong>Q{i + 1}.</strong> {t.q}</div>
                <div className="msg user" style={{ maxWidth: "85%" }}>{t.a}</div>
                <div className="small text-2">{t.fb.acknowledgement} <em>Follow-up to think about:</em> {t.fb.follow_up}</div>
              </div>
            ))}
            {q && !result ? (
              <div className="stack">
                <div className="msg bot" style={{ maxWidth: "100%" }}><strong>Q{turns.length + 1}.</strong> {q}</div>
                <textarea className="input" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Your answer. Aim for 60–120 words with one concrete example." aria-label="Your answer" />
                <div className="row">
                  {speech.supported ? <button className={`btn ${speech.on ? "accent" : ""}`} onClick={speech.toggle} type="button">{speech.on ? <MicOff size={16} /> : <Mic size={16} />}{speech.on ? "Stop" : "Speak"}</button>
                    : <span className="small muted">Voice needs Chrome; typing works everywhere.</span>}
                  <span className="small muted mono">{answer.trim() ? answer.trim().split(/\s+/).length : 0} words</span>
                  <span className="spacer" />
                  <button className="btn primary" disabled={busy || !answer.trim()} onClick={send} type="button">Submit answer</button>
                </div>
              </div>
            ) : null}
            {!q && !result ? <div className="row"><button className="btn primary" disabled={busy} onClick={finish} type="button">Finish and score</button></div> : null}
            {result ? (
              <div className="stack">
                <div className="row"><span className="mono" style={{ fontSize: 36 }}>{result.overall}</span><span className="muted">/100</span><AiMeta ai={result.rubric.ai} /></div>
                <div className="grid g3">
                  {[["Communication", result.rubric.communication], ["Technical accuracy", result.rubric.technicalAccuracy], ["Problem solving", result.rubric.problemSolving]].map(([k, v]) => (
                    <div key={k as string} className="small"><div className="row between"><span>{k}</span><span className="mono">{v}/10</span></div><Meter value={v as number} max={10} /></div>))}
                </div>
                <div className="grid g3 small">
                  <div><span className="label">Strengths</span><ul className="plain">{result.rubric.strengths.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                  <div><span className="label">Improve</span><ul className="plain">{result.rubric.improvements.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                  <div><span className="label">Next steps</span><ul className="plain">{result.rubric.nextSteps.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                </div>
                <div className="row"><button className="btn" onClick={() => { setIv(null); setResult(null); }} type="button">Start another</button></div>
              </div>
            ) : null}
          </div>
        </Card>
      )}
      <Card title="Past interviews">
        {!past?.interviews?.length ? <Empty title="No interviews yet" /> : (
          <table className="t compact"><thead><tr><th>Date</th><th>Role</th><th>Status</th><th className="num">Score</th></tr></thead>
            <tbody>{past.interviews.map((i: Json) => <tr key={i.interview_id}><td className="small">{fmt.dt(i.created_at)}</td><td>{i.role}</td><td>{fmt.title(i.status)}</td><td className="num">{i.overall ?? "—"}</td></tr>)}</tbody></table>
        )}
      </Card>
    </>
  );
}

export default function Page() {
  return <Suspense fallback={null}><Interview /></Suspense>;
}
