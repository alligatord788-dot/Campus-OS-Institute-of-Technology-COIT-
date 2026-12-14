"use client";
import Link from "next/link";
import { useState } from "react";
import { Plus } from "lucide-react";
import { fmt, patch, post, type Json } from "@/lib/api";
import { useApi, useAsync, useMe } from "@/lib/hooks";
import { Card, Empty, ErrorState, Field, Loading, Modal, PageHead, StatusChip } from "@/components/ui";

const TYPE_LABEL: Record<string, string> = { campus_research: "Research", campus_lab: "Lab", campus_ta: "TA" };

const blank = { type: "campus_research", title: "", description: "", skills: "", min_cgpa: "6.5", eligible_departments: "", eligible_batches: "", stipend_or_ctc: "Unpaid", credit_option: true, mode: "onsite", deadline: "" };

export default function Research() {
  const { data, error, reload } = useApi<Json>("/api/faculty/postings");
  const { me } = useMe();
  const { busy, run } = useAsync();
  const [open, setOpen] = useState(false);
  const [openingForm, setOpeningForm] = useState<Json>(blank);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;

  const create = async () => {
    const body = { ...openingForm, min_cgpa: Number(openingForm.min_cgpa || 0), skills_required: openingForm.skills.split(",").map((s: string) => s.trim()).filter(Boolean),
      eligible_departments: openingForm.eligible_departments.split(",").map((s: string) => s.trim().toUpperCase()).filter(Boolean),
      eligible_batches: openingForm.eligible_batches.split(",").map((s: string) => Number(s.trim())).filter(Boolean), location: "On campus" };
    delete body.skills;
    if (await run(() => post("/api/faculty/postings", body), "Opening posted")) { setOpen(false); setOpeningForm(blank); reload(); }
  };
  const toggle = async (p: Json) => { if (await run(() => patch(`/api/faculty/postings/${p.id}`, { status: p.status === "open" ? "closed" : "open" }))) reload(); };

  return (
    <>
      <PageHead title="Research & lab openings" sub="Post projects, lab internships and TA roles. You see applicants to your own postings only."
        actions={<button className="btn primary" onClick={() => { setOpeningForm({ ...blank, eligible_departments: me?.department_code ?? "" }); setOpen(true); }} type="button"><Plus size={16} />New opening</button>} />
      {data.postings.length === 0 ? <Card><Empty title="No openings yet" /></Card> : (
        <Card className="flush">
          <table className="t">
            <thead><tr><th>Opening</th><th>Type</th><th>Deadline</th><th className="num">Applicants</th><th>Pipeline</th><th>Status</th><th /></tr></thead>
            <tbody>{data.postings.map((p: Json) => (
              <tr key={p.id}>
                <td><Link href={`/faculty/research/${p.id}`}><strong>{p.title}</strong></Link><div className="small muted">{p.skills_required.join(", ")}</div></td>
                <td className="small">{TYPE_LABEL[p.type] ?? fmt.title(p.type)}</td><td className="small">{fmt.date(p.deadline)}</td><td className="num">{p.applicants}</td>
                <td><div className="row">{Object.entries(p.status_counts).map(([k, v]) => <span key={k} className="chip outline small">{fmt.title(k)} {v as number}</span>)}</div></td>
                <td><StatusChip status={p.status} /></td>
                <td><div className="row" style={{ flexWrap: "nowrap" }}><Link className="btn sm" href={`/faculty/research/${p.id}`}>Applicants</Link><button className="btn sm" onClick={() => toggle(p)} disabled={busy} type="button">{p.status === "open" ? "Close" : "Reopen"}</button></div></td>
              </tr>))}</tbody>
          </table>
        </Card>
      )}
      {open ? (
        <Modal title="New opening" onClose={() => setOpen(false)}>
          <Field label="Type"><select className="input" value={openingForm.type} onChange={(e) => setOpeningForm({ ...openingForm, type: e.target.value })}>
            <option value="campus_research">Research project</option><option value="campus_lab">Lab internship</option><option value="campus_ta">Teaching assistant</option></select></Field>
          <Field label="Title"><input className="input" value={openingForm.title} onChange={(e) => setOpeningForm({ ...openingForm, title: e.target.value })} /></Field>
          <Field label="Description (at least 20 characters)"><textarea className="input" value={openingForm.description} onChange={(e) => setOpeningForm({ ...openingForm, description: e.target.value })} /></Field>
          <Field label="Skills required (comma separated)"><input className="input" value={openingForm.skills} onChange={(e) => setOpeningForm({ ...openingForm, skills: e.target.value })} placeholder="CFD, Python, Heat transfer" /></Field>
          <div className="grid g2">
            <Field label="Departments (codes)"><input className="input" value={openingForm.eligible_departments} onChange={(e) => setOpeningForm({ ...openingForm, eligible_departments: e.target.value })} placeholder="CHE, ME" /></Field>
            <Field label="Batches"><input className="input" value={openingForm.eligible_batches} onChange={(e) => setOpeningForm({ ...openingForm, eligible_batches: e.target.value })} placeholder="2023, 2024" /></Field>
            <Field label="Minimum CGPA"><input className="input mono" value={openingForm.min_cgpa} onChange={(e) => setOpeningForm({ ...openingForm, min_cgpa: e.target.value })} /></Field>
            <Field label="Deadline"><input className="input" type="date" value={openingForm.deadline} onChange={(e) => setOpeningForm({ ...openingForm, deadline: e.target.value })} /></Field>
            <Field label="Stipend"><input className="input" value={openingForm.stipend_or_ctc} onChange={(e) => setOpeningForm({ ...openingForm, stipend_or_ctc: e.target.value })} /></Field>
            <Field label="Mode"><select className="input" value={openingForm.mode} onChange={(e) => setOpeningForm({ ...openingForm, mode: e.target.value })}><option>onsite</option><option>hybrid</option><option>remote</option></select></Field>
          </div>
          <label className="row small"><input type="checkbox" checked={openingForm.credit_option} onChange={(e) => setOpeningForm({ ...openingForm, credit_option: e.target.checked })} />Can be taken for academic credit</label>
          <div className="row"><button className="btn primary" disabled={busy || !openingForm.title || openingForm.description.length < 20 || !openingForm.deadline} onClick={create} type="button">Post opening</button></div>
        </Modal>
      ) : null}
    </>
  );
}
