"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { BandChip, Card, Loading, Stat, Tabs } from "@/components/ui";

export default function CourseOverview() {
  const { id } = useParams<{ id: string }>();
  const { data } = useApi<Json>(`/api/faculty/courses/${id}`);
  const [filter, setFilter] = useState<"all" | "attention">("attention");
  if (!data) return <Loading />;
  const rows = data.students.filter((s: Json) => filter === "all" || s.band !== "on_track");
  const count = (b: string) => data.students.filter((s: Json) => s.band === b).length;
  return (
    <>
      <div className="grid g4">
        <Stat label="High risk" value={count("at_risk")} tone={count("at_risk") ? "danger" : undefined} hint="Forecast below 40%" />
        <Stat label="Watch" value={count("watch")} hint="Forecast 40–55%" />
        <Stat label="Class attendance" value={fmt.pct(data.class_means.attendance_pct)} />
        <Stat label="Assessments done" value={`${data.assessments_conducted}/${data.assessments_total}`} hint="Forecasts sharpen as marks come in" />
      </div>
      <Card className="flush" title={<div><Tabs value={filter} onChange={setFilter} items={[{ value: "attention", label: "Needs attention" }, { value: "all", label: `All ${data.students.length}` }]} /></div>}>
        <div className="table-wrap">
          <table className="t compact">
            <thead><tr><th>Student</th><th className="num">CGPA</th><th className="num">Attendance</th><th className="num">So far</th><th className="num">Forecast</th><th>Band</th><th>Main reason</th></tr></thead>
            <tbody>{rows.map((s: Json) => {
              const neg = s.factors.find((f: Json) => f.impact < 0);
              return (
                <tr key={s.student_id}>
                  <td><Link href={`/faculty/courses/${id}/students/${s.student_id}`}><strong>{s.name}</strong></Link> <span className="small muted mono">{s.roll_no}</span></td>
                  <td className="num">{s.cgpa?.toFixed(2) ?? "—"}</td>
                  <td className="num" style={{ color: s.attendance_pct < 75 ? "var(--danger)" : undefined }}>{fmt.pct(s.attendance_pct)}</td>
                  <td className="num">{fmt.pct(s.total_so_far)}</td><td className="num">{fmt.pct(s.forecast)}</td>
                  <td>{s.grade ? <span className="chip ok">Grade {s.grade}</span> : <BandChip band={s.band} />}</td>
                  <td className="small text-2">{neg ? `${neg.label} ${neg.value}${neg.unit} (class ${neg.reference}${neg.unit})` : "—"}</td>
                </tr>
              );
            })}</tbody>
          </table>
        </div>
        {rows.length === 0 ? <p className="small muted" style={{ padding: 16 }}>Everyone is on track.</p> : null}
      </Card>
      <p className="small muted">Forecasts come from the institute&apos;s champion model ({data.students[0]?.model_version ?? "—"}); reasons compare each student with this class&apos;s average.</p>
    </>
  );
}
