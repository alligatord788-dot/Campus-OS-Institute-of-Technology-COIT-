"use client";
import Link from "next/link";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, ErrorState, Loading, Meter, PageHead } from "@/components/ui";

export default function FacultyHome() {
  const { data, error } = useApi<Json>("/api/faculty/courses");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={3} />;
  const f = data.faculty;
  return (
    <>
      <PageHead title={`Prof. ${f.name}`} sub={`${f.designation} · ${f.department}${f.lab ? ` · ${f.lab}` : ""} · ${data.term}`} />
      <p className="small muted">You can see only the courses assigned to you and the students enrolled in them.</p>
      <div className="grid g3">
        {data.courses.map((c: Json) => (
          <Card key={c.offering_id} title={<div><Link href={`/faculty/courses/${c.offering_id}`}><h3>{c.code} · {c.title}</h3></Link>
            <span className="small muted">Section {c.section} · {c.credits} credits{c.is_lab ? " · Lab" : ""}</span></div>}>
            <div className="stack">
              <div className="row small"><span className="mono">{c.students}</span> students · <span className="mono">{c.sessions}</span> sessions</div>
              <div className="small"><div className="row between"><span>Average attendance</span><span className="mono">{fmt.pct(c.avg_attendance)}</span></div><Meter value={c.avg_attendance} /></div>
              <div className="row">
                <span className="chip risk">{c.bands.at_risk} high risk</span><span className="chip watch">{c.bands.watch} watch</span><span className="chip ok">{c.bands.on_track} on track</span>
              </div>
              <div className="row small muted">
                <span>{c.feedback_responses} feedback responses</span>·<span>{c.grades_published ? "Grades published" : "Grades not published"}</span>
              </div>
              <div className="row">
                <Link className="btn sm primary" href={`/faculty/courses/${c.offering_id}`}>Open</Link>
                <Link className="btn sm" href={`/faculty/courses/${c.offering_id}/attendance`}>Attendance</Link>
                <Link className="btn sm" href={`/faculty/courses/${c.offering_id}/marks`}>Marks</Link>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </>
  );
}
