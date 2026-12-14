"use client";
import { useParams } from "next/navigation";
import { useRef, useState } from "react";
import { Eye, FileUp, PencilLine, Trash2, Upload } from "lucide-react";
import { api, del, fmt, patch, type Json } from "@/lib/api";
import { useApi, useAsync, useToast } from "@/lib/hooks";
import { Markdown } from "@/components/md";
import { Card, Empty, ErrorState, Field, Loading, Modal } from "@/components/ui";

const KIND: Record<string, string> = { lecture: "Lecture notes", tutorial: "Tutorial", practice: "Practice questions", pyq: "Previous-year paper", reference: "Reference / outline", lab: "Lab manual" };
const blank = { title: "", kind: "lecture", description: "", week: "", text: "" };

export default function Materials() {
  const { id } = useParams<{ id: string }>();
  const { data, error, reload } = useApi<Json>(`/api/faculty/courses/${id}/materials`);
  const { busy, run } = useAsync();
  const toast = useToast();
  const [materialForm, setMaterialForm] = useState<Json>(blank);
  const [mode, setMode] = useState<"file" | "write">("file");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [edit, setEdit] = useState<Json>(null);
  const [view, setView] = useState<Json>(null);
  const input = useRef<HTMLInputElement>(null);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    const fd = new FormData();
    fd.append("title", materialForm.title.trim());
    fd.append("kind", materialForm.kind);
    fd.append("description", materialForm.description.trim());
    if (materialForm.week) fd.append("week", String(materialForm.week));
    if (mode === "file" && file) fd.append("file", file);
    else fd.append("text", materialForm.text);
    setUploading(true);
    try {
      const r = await api<Json>(`/api/faculty/courses/${id}/materials`, { method: "POST", body: fd });
      toast(`Added “${r.title}”. Students can read it now, and the study chat can answer from it.`);
      setMaterialForm(blank); setFile(null); if (input.current) input.current.value = "";
      reload();
    } catch (e2) { toast((e2 as Error).message, "error"); } finally { setUploading(false); }
  };
  const save = async () => {
    const r = await run(() => patch(`/api/faculty/courses/${id}/materials/${edit.id}`, { title: edit.title, description: edit.description, kind: edit.kind, week: edit.week ? Number(edit.week) : null }), "Saved");
    if (r) { setEdit(null); reload(); }
  };
  const remove = async (m: Json) => {
    if (!window.confirm(`Delete “${m.title}”? Students will no longer see it and the study chat will stop using it.`)) return;
    if (await run(() => del(`/api/faculty/courses/${id}/materials/${m.id}`), "Deleted")) reload();
  };
  const preview = async (m: Json) => setView(await api(`/api/faculty/courses/${id}/materials/${m.id}`));

  const ready = materialForm.title.trim().length >= 3 && (mode === "file" ? !!file : materialForm.text.trim().length >= 40);
  return (
    <div className="grid g3" style={{ alignItems: "start" }}>
      <Card className="span2 flush" title={`${data.materials.length} materials for ${data.course.code}`}>
        {data.materials.length === 0 ? <Empty title="No materials yet" line="Upload lecture notes, tutorials or past papers for your students." /> : (
          <table className="t">
            <thead><tr><th>Title</th><th>Type</th><th className="num">Week</th><th className="num">Words</th><th /></tr></thead>
            <tbody>{data.materials.map((m: Json) => (
              <tr key={m.id}>
                <td><strong>{m.title}</strong>{m.description ? <div className="small muted">{m.description}</div> : null}<div className="small muted">{m.filename}</div></td>
                <td className="small">{KIND[m.kind]}</td><td className="num">{m.week ?? "—"}</td><td className="num">{fmt.num(m.words)}</td>
                <td><div className="row" style={{ flexWrap: "nowrap" }}>
                  <button className="btn sm ghost icon-btn" onClick={() => preview(m)} aria-label={`Preview ${m.title}`} title="Preview" type="button"><Eye size={15} /></button>
                  <button className="btn sm ghost icon-btn" onClick={() => setEdit({ ...m, week: m.week ?? "" })} aria-label={`Edit ${m.title}`} title="Edit details" type="button"><PencilLine size={15} /></button>
                  <button className="btn sm ghost icon-btn danger" onClick={() => remove(m)} aria-label={`Delete ${m.title}`} title="Delete" disabled={busy} type="button"><Trash2 size={15} /></button>
                </div></td>
              </tr>))}</tbody>
          </table>
        )}
      </Card>

      <form className="card stack" onSubmit={submit}>
        <h3><Upload size={17} aria-hidden /> Add a material</h3>
        <Field label="Title"><input className="input" value={materialForm.title} onChange={(e) => setMaterialForm({ ...materialForm, title: e.target.value })} placeholder="Lecture 9 – Boiling and condensation" required /></Field>
        <div className="grid g2">
          <Field label="Type"><select className="input" value={materialForm.kind} onChange={(e) => setMaterialForm({ ...materialForm, kind: e.target.value })}>
            {data.kinds.map((k: string) => <option key={k} value={k}>{KIND[k]}</option>)}</select></Field>
          <Field label="Week (optional)"><input className="input" inputMode="numeric" value={materialForm.week} onChange={(e) => setMaterialForm({ ...materialForm, week: e.target.value.replace(/\D/g, "").slice(0, 2) })} /></Field>
        </div>
        <Field label="Short description (optional)"><input className="input" value={materialForm.description} onChange={(e) => setMaterialForm({ ...materialForm, description: e.target.value })} maxLength={500} /></Field>
        <div className="tabs" role="tablist" aria-label="How to add">
          <button role="tab" aria-selected={mode === "file"} onClick={() => setMode("file")} type="button">Upload a file</button>
          <button role="tab" aria-selected={mode === "write"} onClick={() => setMode("write")} type="button">Write notes</button>
        </div>
        {mode === "file" ? (
          <label className="dropzone">
            <FileUp size={22} aria-hidden />
            <span>{file ? file.name : "Choose a PDF, Word (.docx), Markdown or text file"}</span>
            <span className="small muted">Up to 15 MB. Export slides as PDF first.</span>
            <input ref={input} type="file" accept=".pdf,.docx,.md,.txt" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="sr-only" />
          </label>
        ) : (
          <Field label="Notes" hint="Start sections with ## so the study chat can cite them, e.g. ## Nucleate boiling">
            <textarea className="input" rows={8} value={materialForm.text} onChange={(e) => setMaterialForm({ ...materialForm, text: e.target.value })} />
          </Field>
        )}
        <button className="btn primary" disabled={!ready || uploading} type="submit">{uploading ? "Adding…" : "Add for students"}</button>
        <p className="small muted">Students registered in this course see it in their course page, and the course tutor uses it to answer their questions.</p>
      </form>

      {edit ? (
        <Modal title="Edit material details" onClose={() => setEdit(null)}>
          <Field label="Title"><input className="input" value={edit.title} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></Field>
          <div className="grid g2">
            <Field label="Type"><select className="input" value={edit.kind} onChange={(e) => setEdit({ ...edit, kind: e.target.value })}>
              {data.kinds.map((k: string) => <option key={k} value={k}>{KIND[k]}</option>)}</select></Field>
            <Field label="Week"><input className="input" value={edit.week} onChange={(e) => setEdit({ ...edit, week: e.target.value.replace(/\D/g, "").slice(0, 2) })} /></Field>
          </div>
          <Field label="Description"><input className="input" value={edit.description} onChange={(e) => setEdit({ ...edit, description: e.target.value })} /></Field>
          <div className="row"><button className="btn primary" onClick={save} disabled={busy || edit.title.trim().length < 3} type="button">Save changes</button></div>
        </Modal>
      ) : null}
      {view ? (
        <Modal title={view.title} onClose={() => setView(null)}>
          <div className="reader" style={{ maxHeight: "65vh", overflow: "auto" }}><Markdown text={view.text} /></div>
        </Modal>
      ) : null}
    </div>
  );
}
