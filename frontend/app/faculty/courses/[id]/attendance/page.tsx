"use client";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { QrCode, Upload } from "lucide-react";
import { api, fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Field, Loading, Notice, Tabs } from "@/components/ui";

const NEXT: Record<string, string> = { present: "absent", absent: "late", late: "excused", excused: "present" };
const CLS: Record<string, string> = { present: "ok", absent: "risk", late: "watch", excused: "info" };
const today = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);

export default function Attendance() {
  const { id } = useParams<{ id: string }>();
  const { data, reload } = useApi<Json>(`/api/faculty/courses/${id}/attendance`);
  const { busy, run } = useAsync();
  const [mode, setMode] = useState<"manual" | "csv" | "qr">("manual");
  const [date, setDate] = useState(today());
  const [marks, setMarks] = useState<Record<number, string>>({});
  const [qr, setQr] = useState<Json>(null);
  const [left, setLeft] = useState(0);
  const file = useRef<HTMLInputElement>(null);
  const [msg, alertMsg] = useState("");

  useEffect(() => {
    if (!data) return;
    const existing = data.sessions.find((s: Json) => s.date === date && s.slot === 1);
    const m: Record<number, string> = {};
    data.students.forEach((s: Json) => { m[s.student_id] = existing?.records?.[s.student_id] ?? "present"; });
    setMarks(m);
  }, [data, date]);
  useEffect(() => {
    if (!qr) return;
    const t = setInterval(() => {
      const s = Math.max(0, Math.round((new Date(qr.expires_at).getTime() - Date.now()) / 1000));
      setLeft(s);
      if (s % 5 === 0) reload();
    }, 1000);
    return () => clearInterval(t);
  }, [qr, reload]);
  if (!data) return <Loading />;

  const save = async () => { if (await run(() => post(`/api/faculty/courses/${id}/attendance`, { session_date: date, slot: 1, records: marks }), "Attendance saved")) reload(); };
  const csv = async (f: File) => {
    const fd = new FormData(); fd.append("file", f);
    const r = await run(() => api<Json>(`/api/faculty/courses/${id}/attendance/csv?session_date=${date}&slot=1`, { method: "POST", body: fd }));
    if (r) { reload(); alertMsg(`Imported ${r.matched} rows${r.unknown_rolls.length ? `; unknown rolls: ${r.unknown_rolls.join(", ")}` : ""}`); }
  };
  const startQr = async () => { const r = await run(() => post(`/api/faculty/courses/${id}/attendance/qr`)); if (r) setQr(r); };
  const closeQr = async () => { const r = await run(() => post(`/api/faculty/courses/${id}/attendance/qr/${qr.session_id}/close`)); if (r) { alertMsg(`Session closed: ${r.present} present, ${r.absent} marked absent.`); setQr(null); reload(); } };
  const qrSession = qr ? data.sessions.find((s: Json) => s.session_id === qr.session_id) : null;
  const presentCount = Object.values(marks).filter((v) => v === "present" || v === "late").length;

  return (
    <div className="stack">
      <Tabs value={mode} onChange={setMode} items={[{ value: "manual", label: "Roll call" }, { value: "csv", label: "CSV import" }, { value: "qr", label: "Live code" }]} />
      {msg ? <Notice tone="ok">{msg}</Notice> : null}
      {mode === "manual" ? (
        <Card title="Roll call" actions={<><input type="date" className="input" value={date} max={today()} onChange={(e) => setDate(e.target.value)} style={{ width: 170 }} aria-label="Session date" />
          <button className="btn sm" onClick={() => setMarks(Object.fromEntries(Object.keys(marks).map((k) => [k, "present"])))} type="button">All present</button>
          <button className="btn primary" disabled={busy} onClick={save} type="button">Save ({presentCount}/{data.students.length})</button></>}>
          <p className="small muted" style={{ marginBottom: 10 }}>Tap a status to cycle present → absent → late → excused.</p>
          <div className="grid g3">
            {data.students.map((s: Json) => (
              <div key={s.student_id} className="row between card pad-s" style={{ padding: "8px 12px" }}>
                <span className="small"><strong>{s.name}</strong><br /><span className="mono muted">{s.roll_no} · {fmt.pct(s.pct, 0)}</span></span>
                <button className={`chip ${CLS[marks[s.student_id]]}`} style={{ cursor: "pointer", border: 0 }} onClick={() => setMarks({ ...marks, [s.student_id]: NEXT[marks[s.student_id]] })} type="button">
                  {fmt.title(marks[s.student_id])}</button>
              </div>
            ))}
          </div>
        </Card>
      ) : mode === "csv" ? (
        <Card title="Import from CSV">
          <div className="stack">
            <p className="small text-2">Two columns: <span className="mono">roll_no,status</span> where status is present/absent/late/excused (or P/A/L/E). Students missing from the file are marked absent.</p>
            <div className="row">
              <Field label="Session date"><input type="date" className="input" value={date} max={today()} onChange={(e) => setDate(e.target.value)} /></Field>
              <input ref={file} type="file" accept=".csv,text/csv" className="sr-only" onChange={(e) => e.target.files?.[0] && csv(e.target.files[0])} />
              <button className="btn primary" style={{ alignSelf: "flex-end" }} disabled={busy} onClick={() => file.current?.click()} type="button"><Upload size={16} />Choose CSV</button>
            </div>
          </div>
        </Card>
      ) : (
        <Card title="Live attendance code">
          {qr ? (
            <div className="grid g2">
              <div className="stack">
                <div className="code-box" aria-live="polite">{qr.code}</div>
                <p className="small muted">Students enter this code on their Home page. {left > 0 ? <>Expires in <span className="mono">{Math.floor(left / 60)}:{String(left % 60).padStart(2, "0")}</span></> : "Expired."}</p>
                <div className="row"><button className="btn" onClick={startQr} disabled={busy} type="button">New code</button><button className="btn primary" onClick={closeQr} disabled={busy} type="button">Close session</button></div>
              </div>
              <div className="stack">
                <span className="label">Checked in ({Object.keys(qrSession?.records ?? {}).length}/{data.students.length})</span>
                <div className="row">{data.students.filter((s: Json) => qrSession?.records?.[s.student_id]).map((s: Json) => <span key={s.student_id} className="chip ok">{s.name}</span>)}</div>
              </div>
            </div>
          ) : (
            <div className="stack">
              <p className="small text-2">Show a 6-digit code that expires in 5 minutes. Only students enrolled in this course can use it; each student can check in once.</p>
              <div className="row"><button className="btn primary" onClick={startQr} disabled={busy} type="button"><QrCode size={16} />Start live session</button></div>
            </div>
          )}
        </Card>
      )}
      <Card title="Recent sessions" className="flush">
        <div className="table-wrap" style={{ maxHeight: 420 }}>
          <table className="t compact">
            <thead><tr><th>Student</th><th className="num">Overall</th>{data.sessions.slice(0, 10).map((s: Json) => <th key={s.session_id} className="num" title={s.method}>{new Date(s.date).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</th>)}</tr></thead>
            <tbody>{data.students.map((st: Json) => (
              <tr key={st.student_id}><td className="small"><strong>{st.name}</strong></td>
                <td className="num" style={{ color: st.pct < 75 ? "var(--danger)" : undefined }}>{fmt.pct(st.pct, 0)}</td>
                {data.sessions.slice(0, 10).map((s: Json) => { const v = s.records[st.student_id]; return <td key={s.session_id} className="num"><span className={`chip ${CLS[v] ?? ""}`} style={{ height: 20, padding: "0 6px" }}>{v ? v[0].toUpperCase() : "·"}</span></td>; })}
              </tr>))}</tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
