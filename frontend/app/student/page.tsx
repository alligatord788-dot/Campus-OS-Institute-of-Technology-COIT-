"use client";
import Link from "next/link";
import { AlertTriangle, ArrowRight, Flame } from "lucide-react";
import { useState } from "react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync, useToast } from "@/lib/hooks";
import { BandChip, Card, Empty, ErrorState, Loading, Meter, PageHead, Stat, StatusChip } from "@/components/ui";

function CheckIn() {
  const [code, setCode] = useState("");
  const { busy, run } = useAsync();
  const toast = useToast();
  const go = async (e: React.FormEvent) => {
    e.preventDefault();
    const r = await run(() => post<Json>("/api/student/attendance/checkin", { code }));
    if (r) { setCode(""); toast(r.already ? `Already checked in for ${r.course}` : `Checked in for ${r.course} — present`); }

  };
  return (
    <form className="row" onSubmit={go} style={{ flexWrap: "nowrap" }}>
      <input className="input mono" inputMode="numeric" maxLength={6} placeholder="6-digit class code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} aria-label="Class attendance code" style={{ width: 180 }} />
      <button className="btn" disabled={busy || code.length !== 6} type="submit">Check in</button>
    </form>
  );
}

export default function StudentHome() {
  const { data, error } = useApi<Json>("/api/student/home");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;
  const p = data.profile;
  const g = data.gamification;
  return (
    <>
      <PageHead title={`Hello, ${p.name.split(" ")[0]}`} sub={`${data.roll_no} · ${p.department} · Semester ${p.semester}`}
        actions={<CheckIn />} />
      {data.alerts.length ? (
        <div className="card attn stack tight">
          <div className="row"><AlertTriangle size={18} color="var(--accent)" aria-hidden /><strong>Needs attention</strong></div>
          <ul className="list">{data.alerts.map((a: Json, i: number) => (
            <li key={i} className="row between"><span>{a.text}</span><Link className="btn sm" href={a.href}>Open <ArrowRight size={14} /></Link></li>
          ))}</ul>
        </div>
      ) : null}
      <div className="grid g4">
        <Stat label="CGPA" value={p.cgpa?.toFixed(2) ?? "—"} hint="All published grades" />
        <Stat label="Courses this term" value={data.courses.length} hint={`${data.courses.filter((c: Json) => c.band !== "on_track").length} need attention`} />
        <Stat label="Streak" value={<span className="row"><Flame size={22} color="var(--accent)" aria-hidden />{g.streak.current}</span>} hint={`Best ${g.streak.best} days · ${fmt.num(g.xp_total)} XP`} />
        <Stat label="Fee balance" value={fmt.inr(data.fees?.balance)} tone={data.fees?.status === "overdue" ? "accent" : undefined} hint={data.fees ? <StatusChip status={data.fees.status} /> : null} />
      </div>
      <div className="grid g2">
        <Card title="My courses" actions={<Link className="btn sm ghost" href="/student/academics">Details</Link>}>
          <table className="t compact">
            <thead><tr><th>Course</th><th className="num">Attendance</th><th className="num">Marks so far</th><th className="num">Forecast / final</th><th>Status</th></tr></thead>
            <tbody>{data.courses.map((c: Json) => (
              <tr key={c.code}>
                <td><strong>{c.code}</strong> <span className="small muted">{c.title}</span></td>
                <td className="num" style={{ color: c.attendance_pct < 75 ? "var(--danger)" : undefined }}>{fmt.pct(c.attendance_pct)}</td>
                <td className="num">{fmt.pct(c.marks_pct)}</td>
                <td className="num">{c.grade ? fmt.pct(c.final_pct) : fmt.pct(c.predicted_pct)}</td>
                <td>{c.grade ? <span className="chip ok">Grade {c.grade}</span> : <BandChip band={c.band} />}</td>
              </tr>))}</tbody>
          </table>
        </Card>
        <Card title="Matched for you" actions={<Link className="btn sm ghost" href="/student/opportunities">All openings</Link>}>
          {data.opportunities.length === 0 ? <Empty title="No new matches" line="Add skills to your profile to widen your matches." /> : (
            <ul className="list">{data.opportunities.map((o: Json) => (
              <li key={o.id} className="stack tight">
                <div className="row between"><Link href={`/student/opportunities/${o.id}`}><strong>{o.title}</strong></Link><span className="mono">{o.match.match_pct}%</span></div>
                <div className="small muted">{o.organisation} · {o.posted_by} · closes {fmt.date(o.deadline)}</div>
                <Meter value={o.match.match_pct} />
              </li>))}</ul>
          )}
        </Card>
      </div>
      <Card title="Applications">
        {data.applications.length === 0 ? <Empty title="No applications yet" action={<Link className="btn sm" href="/student/opportunities">Browse openings</Link>} /> : (
          <div className="row">{data.applications.map((a: Json, i: number) => (
            <span key={i} className="chip outline">{a.title} · <StatusChip status={a.status} /></span>))}<Link className="btn sm ghost" href="/student/applications">Tracker</Link></div>
        )}
      </Card>
    </>
  );
}
