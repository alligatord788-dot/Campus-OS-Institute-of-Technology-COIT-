"use client";
import { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { FileText, Loader2, Mic, Square } from "lucide-react";
import { api, fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, Field, Meter, PageHead } from "@/components/ui";

/** Voice answers. Preferred: record in the browser and transcribe on the server (works in any modern browser).
 *  Fallback: the browser's own speech recognition (Chrome/Edge). Every failure explains what to do. */
function useVoice(onText: (t: string) => void) {
  const [state, setState] = useState<"idle" | "recording" | "transcribing">("idle");
  const [msg, setMsg] = useState("");
  const [server, setServer] = useState<boolean | null>(null);
  const rec = useRef<any>(null);
  const chunks = useRef<Blob[]>([]);
  const stream = useRef<MediaStream | null>(null);
  useEffect(() => { api<Json>("/api/student/voice").then((r) => setServer(!!r.server)).catch(() => setServer(false)); }, []);
  const browserSR = typeof window !== "undefined" && ("webkitSpeechRecognition" in window || "SpeechRecognition" in window);
  const canRecord = typeof window !== "undefined" && !!navigator.mediaDevices?.getUserMedia && typeof (window as any).MediaRecorder !== "undefined";
  const supported = (server && canRecord) || browserSR;

  const stopTracks = () => { stream.current?.getTracks().forEach((t) => t.stop()); stream.current = null; };
  const micError = (e: any) => {
    const n = e?.name || e?.error || "";
    if (n === "NotAllowedError" || n === "not-allowed" || n === "service-not-allowed") return "Microphone access is blocked. Click the microphone icon in the address bar, allow access, then press Speak again.";
    if (n === "NotFoundError" || n === "audio-capture") return "No microphone was found. Plug one in or type your answer.";
    if (n === "network") return "The browser's speech service couldn't be reached. Type your answer instead.";
    if (n === "no-speech") return "I didn't hear anything. Press Speak and start talking.";
    return "Voice input didn't start. You can type your answer instead.";
  };

  const start = async () => {
    setMsg("");
    if (server && canRecord) {
      try {
        const s = await navigator.mediaDevices.getUserMedia({ audio: true });
        stream.current = s;
        const type = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg"].find((t) => (window as any).MediaRecorder.isTypeSupported?.(t)) || "";
        const mr = new (window as any).MediaRecorder(s, type ? { mimeType: type } : undefined);
        chunks.current = [];
        mr.ondataavailable = (e: any) => { if (e.data?.size) chunks.current.push(e.data); };
        mr.onstop = async () => {
          stopTracks();
          const blob = new Blob(chunks.current, { type: mr.mimeType || "audio/webm" });
          setState("transcribing");
          try {
            const fd = new FormData();
            fd.append("file", blob, `answer.${(mr.mimeType || "audio/webm").includes("mp4") ? "m4a" : (mr.mimeType || "").includes("ogg") ? "ogg" : "webm"}`);
            const r = await api<Json>("/api/student/voice/transcribe", { method: "POST", body: fd });
            if (r.text) onText(r.text); else setMsg("I couldn't make out any words. Try again a little closer to the microphone.");
          } catch (e) { setMsg((e as Error).message); } finally { setState("idle"); }
        };
        mr.start(); rec.current = mr; setState("recording");
      } catch (e) { stopTracks(); setMsg(micError(e)); setState("idle"); }
      return;
    }
    if (browserSR) {
      const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
      const r = new SR();
      r.lang = "en-IN"; r.continuous = true; r.interimResults = false;
      r.onresult = (e: any) => { for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) onText(e.results[i][0].transcript); };
      r.onerror = (e: any) => { setMsg(micError(e)); };
      r.onend = () => setState("idle");
      try { r.start(); rec.current = r; setState("recording"); } catch (e) { setMsg(micError(e)); }
    }
  };
  const stop = () => { try { rec.current?.stop(); } catch { /* already stopped */ } if (!(server && canRecord)) setState("idle"); };
  return { state, msg, supported, start, stop, mode: server && canRecord ? "server" : browserSR ? "browser" : "none" };
}

function Interview() {
  const params = useSearchParams();
  const { data: car } = useApi<Json>("/api/student/careers");
  const { data: past, reload } = useApi<Json>("/api/student/interviews");
  const { data: resumes } = useApi<Json>("/api/student/resumes");
  const [resumeId, setResumeId] = useState("");
  const { busy, run } = useAsync();
  const [role, setRole] = useState(params.get("role") ?? "");
  const opp = params.get("opportunity");
  const [iv, setIv] = useState<Json>(null);
  const [turns, setTurns] = useState<Json[]>([]);
  const [currentQuestion, setCurrentQuestion] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [scorecard, setScorecard] = useState<Json>(null);
  const voice = useVoice((t) => setAnswer((a) => (a ? a + " " : "") + t.trim()));
  useEffect(() => { if (!role && car?.roles?.[0]) setRole(car.roles[0].role_id); }, [car, role]);

  const start = async () => {
    const extra = resumeId ? { resume_id: Number(resumeId) } : {};
    const r = await run(() => post("/api/student/interview/start", opp ? { opportunity_id: Number(opp), role_id: role || null, ...extra } : { role_id: role, ...extra }));
    if (r) { setIv(r); setCurrentQuestion(r.question); setTurns([]); setScorecard(null); setAnswer(""); }
  };
  const send = async () => {
    if (voice.state === "recording") voice.stop();
    const r = await run(() => post(`/api/student/interview/${iv.interview_id}/answer`, { answer }));
    if (r) { setTurns([...turns, { q: currentQuestion, a: answer, fb: r }]); setCurrentQuestion(r.next_question); setAnswer(""); }
  };
  const finish = async () => { const r = await run(() => post(`/api/student/interview/${iv.interview_id}/finish`), "Interview scored"); if (r) { setScorecard(r); reload(); } };

  return (
    <>
      <PageHead title="Interview prep" sub="A five-question mock interview with follow-ups and a scored rubric. Answer by speaking or typing. Attach your resume and the interviewer will ask about your own projects." />
      {!iv ? (
        <Card>
          <div className="row" style={{ alignItems: "flex-end" }}>
            {opp ? <span className="chip info">For opportunity #{opp}</span> : null}
            <Field label="Role"><select className="input" value={role} onChange={(e) => setRole(e.target.value)} style={{ minWidth: 280 }}>
              {car?.roles?.map((r: Json) => <option key={r.role_id} value={r.role_id}>{r.title}</option>)}</select></Field>
            <Field label="Resume (optional)">
              <select className="input" value={resumeId} onChange={(e) => setResumeId(e.target.value)} style={{ minWidth: 240 }}>
                <option value="">Don&apos;t use a resume</option>
                {resumes?.resumes?.map((r: Json) => <option key={r.resume_id ?? r.id} value={r.resume_id ?? r.id}>{r.filename} · ATS {r.ats_score}</option>)}
              </select>
            </Field>
            <button className="btn primary" disabled={busy || !role} onClick={start} type="button">Start interview</button>
          </div>
          <p className="small muted" style={{ marginTop: 10 }}><FileText size={13} aria-hidden /> No resume yet? <a href="/student/resume">Upload or build one</a> and it will appear here.
            With a resume, two of the five questions are about your own projects and experience.</p>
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
            {currentQuestion && !scorecard ? (
              <div className="stack">
                <div className="msg bot" style={{ maxWidth: "100%" }}><strong>Q{turns.length + 1}.</strong> {currentQuestion}</div>
                <textarea className="input" value={answer} onChange={(e) => setAnswer(e.target.value)} placeholder="Your answer. Aim for 60–120 words with one concrete example." aria-label="Your answer" />
                <div className="row">
                  {voice.supported ? (
                    voice.state === "recording" ? <button className="btn accent" onClick={voice.stop} type="button"><Square size={14} />Stop and add to answer</button>
                    : voice.state === "transcribing" ? <button className="btn" disabled type="button"><Loader2 size={16} className="spin" />Writing down what you said…</button>
                    : <button className="btn" onClick={voice.start} type="button"><Mic size={16} />Speak</button>
                  ) : <span className="small muted">Voice input isn&apos;t available in this browser. Type your answer.</span>}
                  {voice.state === "recording" ? <span className="rec-dot" aria-live="polite">Recording</span> : null}
                  <span className="small muted mono">{answer.trim() ? answer.trim().split(/\s+/).length : 0} words</span>
                  <span className="spacer" />
                  <button className="btn primary" disabled={busy || !answer.trim() || voice.state !== "idle"} onClick={send} type="button">Submit answer</button>
                </div>
                {voice.msg ? <p className="small" role="alert" style={{ color: "var(--warning)" }}>{voice.msg}</p> : null}
              </div>
            ) : null}
            {!currentQuestion && !scorecard ? <div className="row"><button className="btn primary" disabled={busy} onClick={finish} type="button">Finish and score</button></div> : null}
            {scorecard ? (
              <div className="stack">
                <div className="row"><span className="mono" style={{ fontSize: 36 }}>{scorecard.overall}</span><span className="muted">/100</span><AiMeta ai={scorecard.rubric.ai} /></div>
                <div className="grid g3">
                  {[["Communication", scorecard.rubric.communication], ["Technical accuracy", scorecard.rubric.technicalAccuracy], ["Problem solving", scorecard.rubric.problemSolving]].map(([k, v]) => (
                    <div key={k as string} className="small"><div className="row between"><span>{k}</span><span className="mono">{v}/10</span></div><Meter value={v as number} max={10} /></div>))}
                </div>
                <div className="grid g3 small">
                  <div><span className="label">Strengths</span><ul className="plain">{scorecard.rubric.strengths.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                  <div><span className="label">Improve</span><ul className="plain">{scorecard.rubric.improvements.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                  <div><span className="label">Next steps</span><ul className="plain">{scorecard.rubric.nextSteps.map((s: string) => <li key={s}>{s}</li>)}</ul></div>
                </div>
                <div className="row"><button className="btn" onClick={() => { setIv(null); setScorecard(null); }} type="button">Start another</button></div>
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
