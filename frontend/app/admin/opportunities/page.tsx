"use client";
import Link from "next/link";
import { useState } from "react";
import { Plus } from "lucide-react";
import { fmt, patch, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Field, Loading, Modal, PageHead, StatusChip, Tabs } from "@/components/ui";

const blank = { type: "corporate_internship", title: "", organisation: "", description: "", skills: "", min_cgpa: "7", eligible_departments: "", eligible_batches: "", stipend_or_ctc: "", location: "", mode: "onsite", deadline: "", verified: true };

export default function Opportunities() {
  const { data, reload } = useApi<Json>("/api/admin/opportunities");
  const { busy, run } = useAsync();
  const [tab, setTab] = useState<"corporate" | "campus">("corporate");
  const [open, setOpen] = useState(false);
  const [postingForm, setPostingForm] = useState<Json>(blank);
  if (!data) return <Loading />;
  const rows = data.opportunities.filter((o: Json) => (tab === "corporate" ? o.manageable : !o.manageable));

  const create = async () => {
    const body = { ...postingForm, min_cgpa: Number(postingForm.min_cgpa || 0), skills_required: postingForm.skills.split(",").map((s: string) => s.trim()).filter(Boolean),
      eligible_departments: postingForm.eligible_departments.split(",").map((s: string) => s.trim().toUpperCase()).filter(Boolean),
      eligible_batches: postingForm.eligible_batches.split(",").map((s: string) => Number(s.trim())).filter(Boolean) };
    delete body.skills;
    if (await run(() => post("/api/admin/opportunities", body), "Drive posted")) { setOpen(false); setPostingForm(blank); reload(); }
  };
  const upd = async (id: number, body: Json, msg: string) => { if (await run(() => patch(`/api/admin/opportunities/${id}`, body), msg)) reload(); };

  return (
    <>
      <PageHead title="Corporate drives" sub="Post and verify internships and jobs. Unverified listings stay hidden from students."
        actions={<button className="btn primary" onClick={() => setOpen(true)} type="button"><Plus size={16} />New drive</button>} />
      <Tabs value={tab} onChange={setTab} items={[{ value: "corporate", label: "Corporate (managed here)" }, { value: "campus", label: "Campus postings (read-only)" }]} />
      <Card className="flush">
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>Listing</th><th>Eligibility</th><th>Deadline</th><th className="num">Applicants</th><th>Status</th><th /></tr></thead>
            <tbody>{rows.map((o: Json) => (
              <tr key={o.id}>
                <td><Link href={`/admin/opportunities/${o.id}`}><strong>{o.title}</strong></Link><div className="small muted">{o.organisation} · {o.stipend_or_ctc}</div></td>
                <td className="small">{o.eligible_departments.join(", ") || "All"} · {o.eligible_batches.join(", ") || "all batches"} · CGPA ≥ {o.min_cgpa}</td>
                <td className="small">{fmt.date(o.deadline)}</td><td className="num">{o.applicants}</td>
                <td><div className="row"><StatusChip status={o.status} />{o.manageable ? (o.verified ? <span className="chip ok">Verified</span> : <span className="chip watch">Unverified</span>) : null}</div></td>
                <td><div className="row"><Link className="btn sm" href={`/admin/opportunities/${o.id}`}>Applicants</Link>
                  {o.manageable ? <>
                    {!o.verified ? <button className="btn sm primary" disabled={busy} onClick={() => upd(o.id, { verified: true }, "Listing verified")} type="button">Verify</button> : null}
                    <button className="btn sm ghost" disabled={busy} onClick={() => upd(o.id, { status: o.status === "open" ? "closed" : "open" }, "Status updated")} type="button">{o.status === "open" ? "Close" : "Reopen"}</button></> : null}</div></td>
              </tr>))}</tbody>
          </table>
        </div>
      </Card>
      <p className="small muted">Companies listed in this deployment are sample organisations and carry a “(demo)” tag so they can't be mistaken for real firms.</p>
      {open ? (
        <Modal title="New corporate drive" onClose={() => setOpen(false)}>
          <div className="grid g2">
            <Field label="Type"><select className="input" value={postingForm.type} onChange={(e) => setPostingForm({ ...postingForm, type: e.target.value })}><option value="corporate_internship">Internship</option><option value="corporate_job">Full-time job</option></select></Field>
            <Field label="Company" hint="“(demo)” is added automatically"><input className="input" value={postingForm.organisation} onChange={(e) => setPostingForm({ ...postingForm, organisation: e.target.value })} /></Field>
          </div>
          <Field label="Title"><input className="input" value={postingForm.title} onChange={(e) => setPostingForm({ ...postingForm, title: e.target.value })} /></Field>
          <Field label="Description"><textarea className="input" value={postingForm.description} onChange={(e) => setPostingForm({ ...postingForm, description: e.target.value })} /></Field>
          <Field label="Skills (comma separated)"><input className="input" value={postingForm.skills} onChange={(e) => setPostingForm({ ...postingForm, skills: e.target.value })} /></Field>
          <div className="grid g2">
            <Field label="Departments"><input className="input" value={postingForm.eligible_departments} onChange={(e) => setPostingForm({ ...postingForm, eligible_departments: e.target.value })} placeholder="CHE, ME (blank = all)" /></Field>
            <Field label="Batches"><input className="input" value={postingForm.eligible_batches} onChange={(e) => setPostingForm({ ...postingForm, eligible_batches: e.target.value })} placeholder="2023" /></Field>
            <Field label="Minimum CGPA"><input className="input mono" value={postingForm.min_cgpa} onChange={(e) => setPostingForm({ ...postingForm, min_cgpa: e.target.value })} /></Field>
            <Field label="Stipend / CTC"><input className="input" value={postingForm.stipend_or_ctc} onChange={(e) => setPostingForm({ ...postingForm, stipend_or_ctc: e.target.value })} /></Field>
            <Field label="Location"><input className="input" value={postingForm.location} onChange={(e) => setPostingForm({ ...postingForm, location: e.target.value })} /></Field>
            <Field label="Deadline"><input className="input" type="date" value={postingForm.deadline} onChange={(e) => setPostingForm({ ...postingForm, deadline: e.target.value })} /></Field>
          </div>
          <label className="row small"><input type="checkbox" checked={postingForm.verified} onChange={(e) => setPostingForm({ ...postingForm, verified: e.target.checked })} />Verified (visible to students immediately)</label>
          <div className="row"><button className="btn primary" disabled={busy || !postingForm.title || !postingForm.organisation || postingForm.description.length < 20 || !postingForm.deadline} onClick={create} type="button">Post drive</button></div>
        </Modal>
      ) : null}
    </>
  );
}
