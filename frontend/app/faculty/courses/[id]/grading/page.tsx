"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Download, Lock } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Loading, Modal, Notice, Stat } from "@/components/ui";

export default function Grading() {
  const { id } = useParams<{ id: string }>();
  const { data, reload } = useApi<Json>(`/api/faculty/courses/${id}/grading`);
  const { busy, run } = useAsync();
  const [bands, setBands] = useState<Json[] | null>(null);
  const [fail, setFail] = useState(35);
  const [state, setState] = useState<Json>(null);
  const [err, setErr] = useState("");
  const [confirm, setConfirm] = useState(false);
  const t = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => { if (data) { setBands(data.curve.bands); setFail(data.curve.abs_fail_pct); setState(data); } }, [data]);
  useEffect(() => {
    if (!bands || !data) return;
    if (t.current) clearTimeout(t.current);
    t.current = setTimeout(async () => {
      try { setState(await post(`/api/faculty/courses/${id}/grading/preview`, { bands, abs_fail_pct: fail })); setErr(""); }
      catch (e) { setErr((e as Error).message); }
    }, 250);
  }, [bands, fail, id, data]);
  if (!data || !bands || !state) return <Loading />;

  const published = data.curve.status === "published";
  const total = bands.reduce((s, b) => s + Number(b.top_pct || 0), 0);
  const setShare = (i: number, v: number) => {
    // Keep the total at 100 by moving the difference into the last band.
    const next = bands.map((b, j) => (j === i ? { ...b, top_pct: v } : { ...b }));
    const last = next.length - 1;
    if (i !== last) next[last].top_pct = Math.max(0, 100 - next.slice(0, last).reduce((s, b) => s + Number(b.top_pct), 0));
    setBands(next);
  };
  const publish = async () => {
    const r = await run(() => post(`/api/faculty/courses/${id}/grading/publish`, { bands, abs_fail_pct: fail }), "Grades published");
    if (r) { setConfirm(false); reload(); }
  };
  const unpublish = async () => { if (await run(() => post(`/api/faculty/courses/${id}/grading/unpublish`), "Grades unpublished")) reload(); };

  return (
    <div className="stack">
      {!state.complete ? <Notice tone="warn">Not every assessment has marks yet. You can preview the curve, but publishing needs all marks — <Link href={`/faculty/courses/${id}/marks`}>enter the remaining marks</Link>.</Notice> : null}
      {published ? <Notice tone="ok"><Lock size={14} style={{ verticalAlign: -2 }} aria-hidden /> Version {data.curve.version} published {fmt.dt(data.curve.published_at)}. Marks are locked until you unpublish.</Notice> : null}
      <div className="grid g4">
        <Stat label="Students graded" value={state.stats.n} />
        <Stat label="Class mean" value={fmt.pct(state.stats.mean)} />
        <Stat label="Highest" value={fmt.pct(state.stats.max)} />
        <Stat label="Below fail floor" value={state.distribution.F ?? 0} tone={state.distribution.F ? "danger" : undefined} hint={`Under ${fail}%`} />
      </div>
      <div className="grid g2">
        <Card title="Curve" actions={<span className={`chip ${Math.abs(total - 100) < 0.01 ? "ok" : "risk"}`}>Shares total {total}%</span>}>
          <table className="t compact">
            <thead><tr><th>Grade</th><th className="num">Points</th><th>Share of passing students</th><th className="num">Students</th></tr></thead>
            <tbody>{bands.map((b, i) => (
              <tr key={b.grade_label}>
                <td><strong>{b.grade_label}</strong></td><td className="num">{b.grade_point}</td>
                <td>
                  <div className="row" style={{ flexWrap: "nowrap" }}>
                    <input type="range" min={0} max={50} step={1} value={b.top_pct} disabled={published || i === bands.length - 1} onChange={(e) => setShare(i, Number(e.target.value))}
                      aria-label={`${b.grade_label} share`} style={{ flex: 1, accentColor: "var(--primary)" }} />
                    <span className="mono small" style={{ width: 40, textAlign: "right" }}>{b.top_pct}%</span>
                  </div>
                </td>
                <td className="num">{state.distribution[b.grade_label] ?? 0}</td>
              </tr>
            ))}</tbody>
          </table>
          <div className="row" style={{ marginTop: 14 }}>
            <label className="small" htmlFor="fail">Absolute fail floor</label>
            <input id="fail" type="range" min={20} max={50} value={fail} disabled={published} onChange={(e) => setFail(Number(e.target.value))} style={{ accentColor: "var(--danger)" }} />
            <span className="mono">{fail}%</span>
          </div>
          <p className="small muted" style={{ marginTop: 8 }}>The last band absorbs the remainder. Equal totals always get the same (higher) grade.</p>
          {err ? <p className="err">{err}</p> : null}
        </Card>
        <Card title="Score distribution">
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={state.histogram} margin={{ top: 8, right: 8, bottom: 0, left: -20 }}>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis dataKey="bin" tick={{ fill: "var(--text-muted)", fontSize: 11 }} stroke="var(--border)" />
                <YAxis allowDecimals={false} tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <Tooltip cursor={{ fill: "var(--primary-soft)" }} contentStyle={{ background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10 }} />
                <Bar dataKey="count" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="sr-only">Students per 10-point band: {state.histogram.map((h: Json) => `${h.bin}: ${h.count}`).join(", ")}</p>
          <div className="row" style={{ marginTop: 8 }}>{Object.entries(state.distribution).map(([g, n]) => <span key={g} className={`chip ${g === "F" ? "risk" : "outline"}`}>{g}: <span className="mono">{n as number}</span></span>)}</div>
        </Card>
      </div>
      <Card className="flush" title={<h3 style={{ padding: "16px 20px 0" }}>Grade sheet</h3>}
        actions={<div className="row" style={{ padding: "16px 20px 0" }}>
          <a className="btn sm" href={`/api/faculty/courses/${id}/grades.csv`}><Download size={14} />CSV</a>
          <a className="btn sm" href={`/api/faculty/courses/${id}/grades.pdf`}><Download size={14} />PDF</a>
          {published ? <button className="btn sm" onClick={unpublish} disabled={busy} type="button">Unpublish</button>
            : <button className="btn primary" onClick={() => setConfirm(true)} disabled={busy || !state.complete || !!err} type="button">Publish grades</button>}</div>}>
        <div className="table-wrap" style={{ maxHeight: 420 }}>
          <table className="t compact">
            <thead><tr><th className="num">Rank</th><th>Roll no</th><th>Student</th><th className="num">Total %</th><th>Grade</th><th className="num">Points</th></tr></thead>
            <tbody>{state.rows.map((r: Json) => (
              <tr key={r.student_id}><td className="num">{r.rank ?? "—"}</td><td className="mono small">{r.roll_no}</td><td>{r.name}</td><td className="num">{r.total_pct.toFixed(2)}</td>
                <td><span className={`chip ${r.grade_label === "F" ? "risk" : r.grade_label.startsWith("A") ? "ok" : "outline"}`}>{r.grade_label}</span></td><td className="num">{r.grade_point}</td></tr>))}</tbody>
          </table>
        </div>
      </Card>
      {confirm ? (
        <Modal title="Publish grades?" onClose={() => setConfirm(false)}>
          <p>Students will see their grades immediately and marks for this course will be locked. You can unpublish later; every publish is versioned and logged.</p>
          <div className="row">{Object.entries(state.distribution).map(([g, n]) => <span key={g} className="chip outline">{g}: {n as number}</span>)}</div>
          <div className="row"><button className="btn primary" onClick={publish} disabled={busy} type="button">Publish now</button><button className="btn" onClick={() => setConfirm(false)} type="button">Cancel</button></div>
        </Modal>
      ) : null}
    </div>
  );
}
