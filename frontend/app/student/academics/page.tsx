"use client";
import Link from "next/link";
import { useEffect } from "react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { ForecastBlock } from "@/components/forecast";
import { Card, ErrorState, Loading, Meter, PageHead, Stat } from "@/components/ui";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

export default function Academics() {
  const { data, error, setData } = useApi<Json>("/api/student/academics");
  const { busy, run } = useAsync();
  useEffect(() => {
    if (!data || typeof window === "undefined" || !window.location.hash) return;
    document.getElementById(window.location.hash.slice(1))?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [data]);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;

  const whatIf = async (oid: number, level: number) => {
    const f = await run(() => post(`/api/student/courses/${oid}/forecast`, { prep_level: level }), "Forecast updated");
    if (f) setData({ ...data, current: data.current.map((c: Json) => (c.offering_id === oid ? { ...c, forecast: f } : c)) });
  };

  return (
    <>
      <PageHead title="Academics" sub="Attendance, marks, published grades and course-wise forecasts." />
      <div className="grid g3">
        <a className="card stat pad-s" href="#history"><span className="label">CGPA</span><div className="value">{data.cgpa?.toFixed(2) ?? "—"}</div><div className="hint">See every semester below</div></a>
        <a className="card stat pad-s" href="#current"><span className="label">This term</span><div className="value">{data.current.length} courses</div><div className="hint">Marks, attendance and forecasts</div></a>
        <Stat label="Latest SGPA" value={data.sgpa.at(-1)?.sgpa.toFixed(2) ?? "—"} hint={data.sgpa.at(-1)?.term} />
      </div>
      {data.sgpa.length > 1 ? (
        <Card title="SGPA by semester" id="history">
          <div style={{ height: 200 }}>
            <ResponsiveContainer>
              <LineChart data={data.sgpa} margin={{ top: 8, right: 16, bottom: 0, left: -16 }}>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis dataKey="term" tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <YAxis domain={[0, 10]} tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <Tooltip contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10 }} />
                <Line dataKey="sgpa" stroke="var(--primary)" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          <p className="sr-only">SGPA by term: {data.sgpa.map((s: Json) => `${s.term} ${s.sgpa}`).join(", ")}</p>
        </Card>
      ) : null}
      <h2 id="current" style={{ scrollMarginTop: 80 }}>This term</h2>
      {data.current.map((c: Json) => (
        <Card key={c.offering_id} title={<div><h3><Link href={`/student/courses/${c.code}`}>{c.code} · {c.title}</Link></h3><span className="small muted">{c.credits} credits · {c.term}</span></div>}
          actions={<>{c.grade ? <span className="chip ok">Grade {c.grade.label} · {c.grade.total_pct.toFixed(1)}%</span> : null}<Link className="btn sm" href={`/student/courses/${c.code}`}>Open course</Link></>}>
          <div className="grid g2">
            <div className="stack">
              <div>
                <div className="row between small"><span>Attendance</span><span className="mono">{c.attendance.present ?? 0}/{c.attendance.total ?? 0} · {fmt.pct(c.attendance.pct)}</span></div>
                <Meter value={c.attendance.pct} tone={c.attendance.pct < 75 ? "danger" : undefined} />
                {c.attendance.pct < 75 ? <p className="small" style={{ color: "var(--danger)", marginTop: 4 }}>Below the 75% requirement.</p> : null}
              </div>
              <table className="t compact">
                <thead><tr><th>Assessment</th><th className="num">Weight</th><th className="num">Score</th></tr></thead>
                <tbody>{c.assessments.map((a: Json) => (
                  <tr key={a.name}><td>{a.score !== null && a.score !== undefined && a.held_on ? <Link href={`/student/assessments/${a.id}`} title="Question-wise review">{a.name}</Link> : a.name}</td><td className="num">{a.weight_pct}%</td>
                    <td className="num">{a.excused ? "Excused" : a.score === null || a.score === undefined ? (a.held_on ? "Not recorded" : "—") : `${a.score}/${a.max_marks}`}</td></tr>))}</tbody>
              </table>
              <div className="small muted">Weighted total so far: <span className="mono">{fmt.pct(c.total_so_far)}</span></div>
            </div>
            <div className="stack">
              <span className="label">Forecast</span>
              <ForecastBlock f={c.forecast} />
              {!c.grade ? (
                <div className="row small">
                  <span className="muted">How prepared do you feel for the end-sem?</span>
                  {[1, 2, 3, 4, 5].map((n) => (
                    <button key={n} className={`btn sm ${c.forecast?.features?.prep_level === n ? "primary" : ""}`} disabled={busy} type="button"
                      onClick={() => whatIf(c.offering_id, n)} aria-label={`Preparation level ${n}`}>{n}</button>
                  ))}
                </div>
              ) : null}
            </div>
          </div>
        </Card>
      ))}
      <Card title="Past grades" className="flush" id={data.sgpa.length > 1 ? undefined : "history"}>
        <div className="table-wrap" style={{ maxHeight: 420 }}>
          <table className="t compact">
            <thead><tr><th>Term</th><th>Course</th><th className="num">Credits</th><th className="num">Total</th><th>Grade</th></tr></thead>
            <tbody>{data.history.map((h: Json, i: number) => (
              <tr key={i}><td className="mono small">{h.term}</td><td><strong>{h.code}</strong> <span className="small muted">{h.title}</span></td>
                <td className="num">{h.credits}</td><td className="num">{h.total_pct.toFixed(1)}</td><td><span className={`chip ${h.grade === "F" ? "risk" : ""}`}>{h.grade}</span></td></tr>))}</tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
