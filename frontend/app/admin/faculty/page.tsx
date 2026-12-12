"use client";
import { useState } from "react";
import { X } from "lucide-react";
import { del, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Loading, PageHead, Tabs } from "@/components/ui";

export default function FacultyCourses() {
  const [dept, setDept] = useState("CHE");
  const { data: fac, error } = useApi<Json>("/api/admin/faculty");
  const { data: offs, reload } = useApi<Json>(`/api/admin/offerings?dept=${dept}`, [dept]);
  const { busy, run } = useAsync();
  const [pick, setPick] = useState<Record<number, string>>({});
  if (error) return <ErrorState error={error} />;
  if (!fac || !offs) return <Loading />;
  const deptFac = fac.faculty.filter((f: Json) => f.department === dept);

  const assign = async (oid: number) => {
    const fid = Number(pick[oid]);
    if (!fid) return;
    if (await run(() => post("/api/admin/assignments", { offering_id: oid, faculty_id: fid }), "Faculty assigned")) reload();
  };
  const unassign = async (aid: number) => { if (await run(() => del(`/api/admin/assignments/${aid}`), "Assignment removed")) reload(); };

  return (
    <>
      <PageHead title="Faculty & course assignment" sub={`Term ${offs.term}. A professor's portal shows exactly the offerings assigned here.`} />
      <Tabs value={dept} onChange={setDept} items={["CHE", "CSE", "EE", "ME"].map((d) => ({ value: d, label: d }))} />
      <div className="grid g3">
        {deptFac.map((f: Json) => (
          <Card key={f.faculty_id} title={<div><h3>{f.name}</h3><span className="small muted">{f.designation}{f.lab ? ` · ${f.lab}` : ""}</span></div>}>
            <div className="row">{f.courses.length ? f.courses.map((c: Json) => <span key={c.offering_id} className="chip primary">{c.code}</span>) : <span className="small muted">No courses this term</span>}</div>
          </Card>
        ))}
      </div>
      <Card className="flush" title={<h3 style={{ padding: "16px 20px 0" }}>Offerings</h3>}>
        <table className="t compact">
          <thead><tr><th>Course</th><th className="num">Sem</th><th className="num">Students</th><th>Faculty</th><th>Assign</th></tr></thead>
          <tbody>{offs.offerings.map((o: Json) => (
            <tr key={o.offering_id}>
              <td><strong>{o.code}</strong> <span className="small muted">{o.title}</span></td><td className="num">{o.semester_level}</td><td className="num">{o.students}</td>
              <td><div className="row">{o.faculty.length ? o.faculty.map((f: Json) => (
                <span key={f.assignment_id} className="chip outline">{f.name}
                  <button aria-label={`Remove ${f.name}`} onClick={() => unassign(f.assignment_id)} disabled={busy} type="button" style={{ border: 0, background: "none", color: "inherit", cursor: "pointer", padding: 0, display: "inline-flex" }}><X size={12} /></button></span>))
                : <span className="chip watch">Unassigned</span>}</div></td>
              <td><div className="row" style={{ flexWrap: "nowrap" }}>
                <select className="input" style={{ height: 30, width: 180 }} value={pick[o.offering_id] ?? ""} onChange={(e) => setPick({ ...pick, [o.offering_id]: e.target.value })} aria-label={`Faculty for ${o.code}`}>
                  <option value="">Choose…</option>{deptFac.filter((f: Json) => !o.faculty.some((x: Json) => x.faculty_id === f.faculty_id)).map((f: Json) => <option key={f.faculty_id} value={f.faculty_id}>{f.name}</option>)}</select>
                <button className="btn sm" disabled={busy || !pick[o.offering_id]} onClick={() => assign(o.offering_id)} type="button">Assign</button></div></td>
            </tr>))}</tbody>
        </table>
      </Card>
    </>
  );
}
