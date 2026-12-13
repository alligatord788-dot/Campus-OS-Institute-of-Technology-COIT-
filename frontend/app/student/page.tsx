"use client";
import Link from "next/link";
import { AlertTriangle, ArrowRight, Flame } from "lucide-react";
import { useRouter } from "next/navigation";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { BandChip, Card, Empty, ErrorState, Loading, Meter, PageHead, StatusChip } from "@/components/ui";

export default function StudentHome() {
  const router = useRouter();
  const { data, error } = useApi<Json>("/api/student/home");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;
  const p = data.profile;
  const g = data.gamification;
  return (
    <>
      <PageHead title={`Hello, ${p.name.split(" ")[0]}`} sub={`${data.roll_no} · ${p.department} · Semester ${p.semester}`}
        actions={<Link className="btn" href="/student/academics">All my academics</Link>} />
      {data.alerts.length ? (
        <div className="card attn stack tight">
          <div className="row"><AlertTriangle size={18} color="var(--accent)" aria-hidden /><strong>Needs attention</strong></div>
          <ul className="list">{data.alerts.map((a: Json, i: number) => (
            <li key={i} className="row between"><span>{a.text}</span><Link className="btn sm" href={a.href}>Open <ArrowRight size={14} /></Link></li>
          ))}</ul>
        </div>
      ) : null}
      <div className="grid g4">
        <Link className="card stat pad-s" href="/student/academics#history">
          <span className="label">CGPA <ArrowRight size={14} className="go" aria-hidden /></span>
          <div className="value">{p.cgpa?.toFixed(2) ?? "—"}</div><div className="hint">Semester-wise SGPA and past grades</div>
        </Link>
        <Link className="card stat pad-s" href="/student/academics#current">
          <span className="label">Courses this term <ArrowRight size={14} className="go" aria-hidden /></span>
          <div className="value">{data.courses.length}</div><div className="hint">{data.courses.filter((c: Json) => c.band !== "on_track" && !c.grade).length} need attention</div>
        </Link>
        <Link className="card stat pad-s" href="/student/leaderboard">
          <span className="label">Campus score <ArrowRight size={14} className="go" aria-hidden /></span>
          <div className="value">{g.campus.score}</div>
          <div className="hint"><span className="rank" data-tier={g.campus.rank.tier}>{g.campus.rank.name}</span> · <Flame size={13} color="var(--accent)" aria-hidden /> {g.streak.current}-day study streak</div>
        </Link>
        <Link className="card stat pad-s" href="/student/fees">
          <span className="label">Fee balance <ArrowRight size={14} className="go" aria-hidden /></span>
          <div className="value" style={{ color: data.fees?.status === "overdue" ? "var(--accent)" : undefined }}>{fmt.inr(data.fees?.balance)}</div>
          <div className="hint">{data.fees ? <StatusChip status={data.fees.status} /> : null}</div>
        </Link>
      </div>
      <div className="grid g2">
        <Card title="My courses" actions={<span className="small muted">Open a course for notes, marks and the study chat</span>}>
          <table className="t compact">
            <thead><tr><th>Course</th><th className="num">Attendance</th><th className="num">Marks so far</th><th className="num">Forecast / final</th><th>Status</th></tr></thead>
            <tbody>{data.courses.map((c: Json) => (
              <tr key={c.code} className="clickable" onClick={() => router.push(`/student/courses/${c.code}`)}>
                <td><Link href={`/student/courses/${c.code}`} onClick={(e) => e.stopPropagation()}><strong>{c.code}</strong></Link> <span className="small muted">{c.title}</span></td>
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
