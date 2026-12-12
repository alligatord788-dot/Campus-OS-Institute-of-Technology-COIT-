"use client";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { ClipboardPaste } from "lucide-react";
import { del, fmt, patch, post, put, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Field, Loading, Modal, Notice } from "@/components/ui";

type Cell = { score: number | null; excused: boolean };
const TYPES = ["quiz", "assignment", "lab", "midsem", "endsem", "project"];

function AssessmentEditor({ oid, items, onClose, onChanged }: { oid: string; items: Json[]; onClose: () => void; onChanged: () => void }) {
  const { busy, run } = useAsync();
  const [rows, setRows] = useState<Json[]>(items.map((a) => ({ ...a })));
  const [add, setAdd] = useState({ name: "", type: "quiz", max_marks: "10", weight_pct: "5" });
  const total = rows.reduce((s, r) => s + Number(r.weight_pct || 0), 0);
  const saveRow = async (r: Json) => {
    if (await run(() => patch(`/api/faculty/courses/${oid}/assessments/${r.assessment_id}`, { name: r.name, type: r.type, max_marks: Number(r.max_marks), weight_pct: Number(r.weight_pct) }), "Assessment updated")) onChanged();
  };
  const remove = async (r: Json) => {
    if (await run(() => del(`/api/faculty/courses/${oid}/assessments/${r.assessment_id}`), "Assessment removed")) { setRows(rows.filter((x) => x.assessment_id !== r.assessment_id)); onChanged(); }
  };
  const create = async () => {
    const r = await run(() => post(`/api/faculty/courses/${oid}/assessments`, { ...add, max_marks: Number(add.max_marks), weight_pct: Number(add.weight_pct) }), "Assessment added");
    if (r) { setRows([...rows, { assessment_id: r.assessment_id, ...add }]); setAdd({ name: "", type: "quiz", max_marks: "10", weight_pct: "5" }); onChanged(); }
  };
  return (
    <Modal title="Assessments" onClose={onClose}>
      <Notice tone={Math.abs(total - 100) < 0.01 ? "ok" : "warn"}>Weights add up to <span className="mono">{total}%</span>{Math.abs(total - 100) < 0.01 ? "." : " — they should total 100% before you publish."}</Notice>
      <table className="t compact">
        <thead><tr><th>Name</th><th>Type</th><th className="num">Max</th><th className="num">Weight %</th><th /></tr></thead>
        <tbody>{rows.map((r, i) => (
          <tr key={r.assessment_id}>
            <td><input className="input" style={{ height: 30 }} value={r.name} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, name: e.target.value } : x))} aria-label="Name" /></td>
            <td><select className="input" style={{ height: 30 }} value={r.type} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, type: e.target.value } : x))} aria-label="Type">{TYPES.map((t) => <option key={t}>{t}</option>)}</select></td>
            <td><input className="grid-input" value={r.max_marks} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, max_marks: e.target.value } : x))} aria-label="Max marks" /></td>
            <td><input className="grid-input" value={r.weight_pct} onChange={(e) => setRows(rows.map((x, j) => j === i ? { ...x, weight_pct: e.target.value } : x))} aria-label="Weight" /></td>
            <td><div className="row" style={{ flexWrap: "nowrap" }}><button className="btn sm" disabled={busy} onClick={() => saveRow(r)} type="button">Save</button><button className="btn sm ghost danger" disabled={busy} onClick={() => remove(r)} type="button">Delete</button></div></td>
          </tr>))}</tbody>
      </table>
      <div className="row" style={{ alignItems: "flex-end" }}>
        <Field label="New assessment"><input className="input" value={add.name} onChange={(e) => setAdd({ ...add, name: e.target.value })} placeholder="e.g. Quiz 3" /></Field>
        <Field label="Type"><select className="input" value={add.type} onChange={(e) => setAdd({ ...add, type: e.target.value })}>{TYPES.map((t) => <option key={t}>{t}</option>)}</select></Field>
        <Field label="Max"><input className="input mono" style={{ width: 70 }} value={add.max_marks} onChange={(e) => setAdd({ ...add, max_marks: e.target.value })} /></Field>
        <Field label="Weight %"><input className="input mono" style={{ width: 70 }} value={add.weight_pct} onChange={(e) => setAdd({ ...add, weight_pct: e.target.value })} /></Field>
        <button className="btn primary" disabled={busy || add.name.trim().length < 2} onClick={create} type="button">Add</button>
      </div>
      <p className="small muted">An assessment with recorded marks can't be deleted. Everything is locked while grades are published.</p>
    </Modal>
  );
}

/** Mirrors backend grading.weighted_total: absent = 0, excused leaves the denominator. */
function weighted(asmts: Json[], cells: Record<number, Cell>, conducted: Set<number>) {
  let num = 0, den = 0;
  for (const a of asmts) {
    if (!conducted.has(a.assessment_id)) continue;
    const c = cells[a.assessment_id];
    if (c?.excused) continue;
    den += a.weight_pct;
    num += (Math.max(0, Math.min(c?.score ?? 0, a.max_marks)) / a.max_marks) * a.weight_pct;
  }
  return den ? (100 * num) / den : null;
}

export default function Marks() {
  const { id } = useParams<{ id: string }>();
  const { data, reload } = useApi<Json>(`/api/faculty/courses/${id}/marks`);
  const { busy, run } = useAsync();
  const [active, setActive] = useState<number | null>(null);
  const [edits, setEdits] = useState<Record<number, Record<number, Cell>>>({});
  const [paste, setPaste] = useState(false);
  const [text, setText] = useState("");
  const [preview, setPreview] = useState<Json>(null);
  const [editing, setEditing] = useState(false);

  useEffect(() => {
    if (data && active === null) {
      const next = data.assessments.find((a: Json) => !a.held_on) ?? data.assessments[0];
      setActive(next?.assessment_id ?? null);
    }
  }, [data, active]);

  const conducted = useMemo(() => {
    const s = new Set<number>();
    data?.assessments.forEach((a: Json) => {
      const hasEdit = Object.values(edits).some((row) => row[a.assessment_id]?.score !== null && row[a.assessment_id]?.score !== undefined);
      const hasScore = data.rows.some((r: Json) => r.scores[a.assessment_id]?.score !== null);
      if (a.held_on || hasScore || hasEdit) s.add(a.assessment_id);
    });
    return s;
  }, [data, edits]);
  if (!data) return <Loading />;
  const asm = data.assessments.find((a: Json) => a.assessment_id === active);

  const cell = (sid: number, aid: number): Cell => edits[sid]?.[aid] ?? data.rows.find((r: Json) => r.student_id === sid).scores[aid];
  const setCell = (sid: number, aid: number, c: Cell) => setEdits((e) => ({ ...e, [sid]: { ...(e[sid] ?? {}), [aid]: c } }));
  const dirty = Object.values(edits).some((row) => active !== null && row[active]);
  const invalid = data.rows.some((r: Json) => { const c = cell(r.student_id, active!); return c?.score !== null && c?.score !== undefined && (c.score < 0 || c.score > (asm?.max_marks ?? 0)); });

  const save = async () => {
    const scores = data.rows.filter((r: Json) => edits[r.student_id]?.[active!]).map((r: Json) => ({ student_id: r.student_id, ...edits[r.student_id][active!] }));
    const res = await run(() => put(`/api/faculty/courses/${id}/assessments/${active}/scores`, { scores }));
    if (res) { setEdits({}); reload(); }
  };
  const doParse = async () => { const r = await run(() => post(`/api/faculty/courses/${id}/assessments/${active}/parse`, { text })); if (r) setPreview(r); };
  const applyPaste = async () => {
    const r = await run(() => put(`/api/faculty/courses/${id}/assessments/${active}/scores`, { scores: preview.rows }), `Saved ${preview.rows.length} marks`);
    if (r) { setPaste(false); setPreview(null); setText(""); setEdits({}); reload(); }
  };

  return (
    <div className="stack">
      <Card title="Assessments" actions={<><span className="small muted">Weights add up to {data.assessments.reduce((s: number, a: Json) => s + a.weight_pct, 0)}%</span><button className="btn sm" onClick={() => setEditing(true)} type="button">Edit assessments</button></>}>
        <div className="row">
          {data.assessments.map((a: Json) => (
            <button key={a.assessment_id} className={`btn sm ${a.assessment_id === active ? "primary" : ""}`} onClick={() => setActive(a.assessment_id)} type="button">
              {a.name} <span className="mono" style={{ opacity: 0.8 }}>{a.weight_pct}%</span>{!a.held_on ? <span className="chip accent" style={{ height: 18 }}>pending</span> : null}
            </button>
          ))}
        </div>
      </Card>
      {asm ? (
        <Card className="flush" title={<div><h3>{asm.name}</h3><span className="small muted">Out of {asm.max_marks} · weight {asm.weight_pct}% · {asm.held_on ? `held ${fmt.date(asm.held_on)}` : "not held yet"}</span></div>}
          actions={<div className="row">
            <button className="btn" onClick={() => setPaste(true)} type="button"><ClipboardPaste size={16} />Paste from Excel</button>
            <button className="btn primary" onClick={save} disabled={busy || !dirty || invalid} type="button">Save {asm.name}</button></div>}>
          {invalid ? <div style={{ padding: "0 20px 10px" }}><Notice tone="danger">Some marks are outside 0–{asm.max_marks}. Fix the highlighted cells to save.</Notice></div> : null}
          <div className="table-wrap" style={{ maxHeight: 560 }}>
            <table className="t compact">
              <thead><tr><th>Roll no</th><th>Student</th>{data.assessments.map((a: Json) => <th key={a.assessment_id} className="num" style={{ color: a.assessment_id === active ? "var(--primary)" : undefined }}>{a.name}</th>)}<th className="num">Total %</th></tr></thead>
              <tbody>{data.rows.map((r: Json) => {
                const cells = Object.fromEntries(data.assessments.map((a: Json) => [a.assessment_id, cell(r.student_id, a.assessment_id)]));
                const total = weighted(data.assessments, cells, conducted);
                return (
                  <tr key={r.student_id}>
                    <td className="mono small">{r.roll_no}</td><td className="small">{r.name}</td>
                    {data.assessments.map((a: Json) => {
                      const c = cells[a.assessment_id] as Cell;
                      if (a.assessment_id !== active) return <td key={a.assessment_id} className="num small">{c?.excused ? "EX" : c?.score ?? (a.held_on ? "AB" : "")}</td>;
                      const bad = c?.score !== null && c?.score !== undefined && (c.score < 0 || c.score > a.max_marks);
                      return (
                        <td key={a.assessment_id} className="num">
                          <input className={`grid-input ${bad ? "bad" : ""}`} inputMode="decimal" aria-label={`${r.name} ${a.name}`} aria-invalid={bad}
                            value={c?.excused ? "EX" : c?.score ?? ""}
                            onChange={(e) => {
                              const v = e.target.value.trim().toUpperCase();
                              setCell(r.student_id, a.assessment_id, v === "EX" ? { score: null, excused: true } : v === "" || v === "AB" ? { score: null, excused: false } : { score: Number(v), excused: false });
                            }}
                            onKeyDown={(e) => {
                              if (e.key === "Enter" || e.key === "ArrowDown" || e.key === "ArrowUp") {
                                e.preventDefault();
                                const inputs = Array.from(document.querySelectorAll<HTMLInputElement>(".grid-input"));
                                const i = inputs.indexOf(e.currentTarget);
                                inputs[e.key === "ArrowUp" ? i - 1 : i + 1]?.focus();
                              }
                            }} />
                        </td>
                      );
                    })}
                    <td className="num"><strong>{total === null ? "—" : total.toFixed(1)}</strong></td>
                  </tr>
                );
              })}</tbody>
            </table>
          </div>
          <p className="small muted" style={{ padding: "10px 20px" }}>Type <span className="mono">EX</span> for excused (left out of the total) or leave blank for absent (counts as 0). Enter / arrow keys move down.</p>
        </Card>
      ) : null}
      {editing ? <AssessmentEditor oid={id} items={data.assessments} onClose={() => setEditing(false)} onChanged={reload} /> : null}
      {paste && asm ? (
        <Modal title={`Paste marks · ${asm.name}`} onClose={() => { setPaste(false); setPreview(null); }}>
          {!preview ? (
            <>
              <Field label="Copy two columns from Excel or Sheets: roll number and marks" hint="Tabs, commas or semicolons all work. AB = absent, EX = excused.">
                <textarea className="input mono" style={{ minHeight: 220, fontSize: 13 }} value={text} onChange={(e) => setText(e.target.value)} placeholder={"24CHE001\t38\n24CHE002\t41.5"} />
              </Field>
              <div className="row"><button className="btn primary" disabled={busy || !text.trim()} onClick={doParse} type="button">Check</button></div>
            </>
          ) : (
            <>
              <Notice tone={preview.problems.length ? "warn" : "ok"}>{preview.rows.length} rows ready{preview.problems.length ? `, ${preview.problems.length} need fixing` : ""}{preview.missing_rolls.length ? `, ${preview.missing_rolls.length} students not in the paste` : ""}.</Notice>
              {preview.problems.length ? <ul className="plain small">{preview.problems.map((p: Json) => <li key={p.line}>Line {p.line} ({p.roll_no}): {p.issue}</li>)}</ul> : null}
              <div className="table-wrap" style={{ maxHeight: 260 }}>
                <table className="t compact"><thead><tr><th>Roll</th><th>Name</th><th className="num">Marks</th></tr></thead>
                  <tbody>{preview.rows.map((r: Json) => <tr key={r.student_id}><td className="mono small">{r.roll_no}</td><td className="small">{r.name}</td><td className="num">{r.excused ? "EX" : r.score ?? "AB"}</td></tr>)}</tbody></table>
              </div>
              <div className="row"><button className="btn primary" disabled={busy || preview.rows.length === 0} onClick={applyPaste} type="button">Save {preview.rows.length} marks</button>
                <button className="btn" onClick={() => setPreview(null)} type="button">Edit paste</button></div>
            </>
          )}
        </Modal>
      ) : null}
    </div>
  );
}
