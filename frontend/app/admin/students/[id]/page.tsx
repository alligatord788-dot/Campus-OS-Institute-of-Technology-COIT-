"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { BandChip, Card, ErrorState, Loading, PageHead, Stat, StatusChip } from "@/components/ui";

export default function StudentProfile() {
  const { id } = useParams<{ id: string }>();
  const { data, error } = useApi<Json>(`/api/admin/students/${id}`);
  if (error) return <ErrorState error={error} notFound="Student not found" />;
  if (!data) return <Loading />;
  const s = data.student;
  const c = data.context;
  return (
    <>
      <PageHead title={s.name} sub={`${s.roll_no} · ${c.department} · batch ${s.batch} · semester ${s.semester}`} actions={<Link className="btn ghost" href="/admin/students">Directory</Link>} />
      <div className="grid g4">
        <Stat label="CGPA" value={s.cgpa?.toFixed(2) ?? "—"} />
        <Stat label="Career goal" value={<span style={{ fontSize: 18 }}>{c.career_goal ?? "—"}</span>} />
        <Stat label="Latest ATS" value={c.latest_ats_score ?? "—"} />
        <Stat label="Rating" value={c.rating ? Math.round(c.rating) : "—"} />
      </div>
      <div className="grid g2">
        <Card title="Current courses">
          <table className="t compact"><thead><tr><th>Course</th><th className="num">Attendance</th><th className="num">Forecast</th><th>Band</th></tr></thead>
            <tbody>{c.courses.map((x: Json) => <tr key={x.code}><td><strong>{x.code}</strong> <span className="small muted">{x.title}</span></td><td className="num">{fmt.pct(x.attendance_pct)}</td><td className="num">{fmt.pct(x.predicted_pct)}</td><td><BandChip band={x.band} /></td></tr>)}</tbody></table>
        </Card>
        <Card title="SGPA by term">
          <div className="row">{data.sgpa.map((t: Json) => <span key={t.term} className="chip outline"><span className="mono">{t.term}</span> {t.sgpa.toFixed(2)}</span>)}</div>
          <h3 style={{ margin: "16px 0 8px", fontSize: 15 }}>Invoices</h3>
          <ul className="list small">{data.invoices.map((i: Json) => <li key={i.invoice_id} className="row between"><span className="mono">{i.term}</span><span>{fmt.inr(i.balance)} balance</span><StatusChip status={i.status} /></li>)}</ul>
        </Card>
      </div>
      <Card title="Applications">
        {c.applications.length ? <div className="row">{c.applications.map((a: Json, i: number) => <span key={i} className="chip outline">{a.title} · {a.organisation} · <StatusChip status={a.status} /></span>)}</div> : <p className="small muted">None.</p>}
      </Card>
    </>
  );
}
