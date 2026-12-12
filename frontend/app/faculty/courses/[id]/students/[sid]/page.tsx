"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { ForecastBlock } from "@/components/forecast";
import { Card, ErrorState, Loading } from "@/components/ui";

export default function StudentDrill() {
  const { id, sid } = useParams<{ id: string; sid: string }>();
  const { data, error } = useApi<Json>(`/api/faculty/courses/${id}/students/${sid}`);
  if (error) return <ErrorState error={error} notFound="This student isn't enrolled in your course" />;
  if (!data) return <Loading />;
  const s = data.student;
  const att = data.attendance;
  return (
    <>
      <div className="row between"><div><h2>{s.name}</h2><span className="small muted mono">{s.roll_no} · {s.department} · batch {s.batch} · CGPA {s.cgpa?.toFixed(2)}</span></div>
        <Link className="btn ghost" href={`/faculty/courses/${id}`}>Back to class</Link></div>
      <p className="small muted">Only this course&apos;s data is shown. Other courses and personal details stay private.</p>
      <div className="grid g2">
        <Card title="Forecast for this course"><ForecastBlock f={data.forecast} /></Card>
        <Card title="Assessments">
          <table className="t compact"><thead><tr><th>Assessment</th><th className="num">Weight</th><th className="num">Score</th></tr></thead>
            <tbody>{data.assessments.map((a: Json) => <tr key={a.assessment_id}><td>{a.name}</td><td className="num">{a.weight_pct}%</td>
              <td className="num">{a.excused ? "Excused" : a.score ?? (a.held_on ? "Absent" : "—")}{a.score !== null && a.score !== undefined ? `/${a.max_marks}` : ""}</td></tr>)}</tbody></table>
        </Card>
      </div>
      <Card title={`Attendance · ${att.filter((a: Json) => a.status === "present" || a.status === "late").length}/${att.filter((a: Json) => a.status !== "excused").length} present`}>
        <div className="row" style={{ gap: 4 }}>{att.map((a: Json, i: number) => (
          <span key={i} title={`${fmt.date(a.date)}: ${a.status}`} className={`chip ${a.status === "absent" ? "risk" : a.status === "late" ? "watch" : a.status === "excused" ? "info" : "ok"}`} style={{ height: 22, padding: "0 6px" }}>
            {a.status[0].toUpperCase()}</span>))}</div>
        <p className="small muted" style={{ marginTop: 8 }}>P present · L late · A absent · E excused</p>
      </Card>
    </>
  );
}
