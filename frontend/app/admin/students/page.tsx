"use client";
import Link from "next/link";
import { useState } from "react";
import type { Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, ErrorState, Loading, PageHead } from "@/components/ui";

export default function Students() {
  const [dept, setDept] = useState("");
  const [batch, setBatch] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [query, setQuery] = useState("");
  const { data, error } = useApi<Json>(`/api/admin/students?${new URLSearchParams(Object.entries({ dept, batch, q: query }).filter(([, v]) => v)).toString()}`, [dept, batch, query]);
  return (
    <>
      <PageHead title="Students" sub="Master directory. Open a student for their academic profile, forecasts and fees." />
      <Card>
        <form className="row" onSubmit={(e) => { e.preventDefault(); setQuery(searchTerm); }}>
          <select className="input" style={{ width: 160 }} value={dept} onChange={(e) => setDept(e.target.value)} aria-label="Department">
            <option value="">All departments</option>{["CHE", "CSE", "EE", "ME"].map((d) => <option key={d}>{d}</option>)}</select>
          <select className="input" style={{ width: 140 }} value={batch} onChange={(e) => setBatch(e.target.value)} aria-label="Batch">
            <option value="">All batches</option>{[2023, 2024, 2025, 2026].map((b) => <option key={b}>{b}</option>)}</select>
          <input className="input" style={{ width: 260 }} placeholder="Name or roll number" value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} aria-label="Search" />
          <button className="btn" type="submit">Search</button>
          <span className="spacer" /><span className="small muted">{data?.students.length ?? 0} students</span>
        </form>
      </Card>
      {error ? <ErrorState error={error} /> : !data ? <Loading /> : (
        <Card className="flush">
          <div className="table-wrap" style={{ maxHeight: 640 }}>
            <table className="t compact">
              <thead><tr><th>Roll no</th><th>Name</th><th>Department</th><th className="num">Batch</th><th className="num">Semester</th><th className="num">CGPA</th></tr></thead>
              <tbody>{data.students.map((s: Json) => (
                <tr key={s.student_id}><td className="mono small">{s.roll_no}</td><td><Link href={`/admin/students/${s.student_id}`}>{s.name}</Link></td><td>{s.department}</td>
                  <td className="num">{s.batch}</td><td className="num">{s.semester}</td><td className="num" style={{ color: (s.cgpa ?? 10) < 6 ? "var(--danger)" : undefined }}>{s.cgpa?.toFixed(2) ?? "—"}</td></tr>))}</tbody>
            </table>
          </div>
        </Card>
      )}
    </>
  );
}
