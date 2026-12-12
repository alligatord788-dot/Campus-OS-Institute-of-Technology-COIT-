"use client";
import { useEffect, useState } from "react";
import { X } from "lucide-react";
import { patch, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, PageHead } from "@/components/ui";

function TagEditor({ label, values, onChange, placeholder }: { label: string; values: string[]; onChange: (v: string[]) => void; placeholder: string }) {
  const [draft, setDraft] = useState("");
  const add = () => {
    const parts = draft.split(",").map((s) => s.trim()).filter(Boolean);
    if (parts.length) onChange(Array.from(new Set([...values, ...parts])));
    setDraft("");
  };
  return (
    <Field label={label}>
      <div className="row">
        {values.map((v) => (
          <span key={v} className="chip primary">{v}
            <button type="button" aria-label={`Remove ${v}`} onClick={() => onChange(values.filter((x) => x !== v))}
              style={{ border: 0, background: "none", color: "inherit", cursor: "pointer", padding: 0, display: "inline-flex" }}><X size={12} /></button>
          </span>
        ))}
      </div>
      <div className="row" style={{ flexWrap: "nowrap" }}>
        <input className="input" value={draft} placeholder={placeholder} onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); add(); } }} />
        <button className="btn" type="button" onClick={add}>Add</button>
      </div>
    </Field>
  );
}

export default function Profile() {
  const { data, error, setData } = useApi<Json>("/api/student/profile");
  const { busy, run } = useAsync();
  const [form, setForm] = useState<Json>(null);
  useEffect(() => { if (data) setForm({ interests: data.interests, skills: data.skills, career_goal: data.career_goal ?? "", prep_level: data.prep_level }); }, [data]);
  if (error) return <ErrorState error={error} />;
  if (!data || !form) return <Loading />;

  const save = async () => {
    const r = await run(() => patch("/api/student/profile", form), "Profile saved — forecasts and matches updated");
    if (r) setData(r);
  };
  return (
    <>
      <PageHead title="Profile" sub="Your interests, skills and goal drive career matches, opportunity match % and forecasts." actions={<button className="btn primary" onClick={save} disabled={busy} type="button">Save profile</button>} />
      <div className="grid g2">
        <Card title="About you">
          <dl className="kv">
            <dt>Name</dt><dd>{data.name}</dd><dt>Roll no</dt><dd className="mono">{data.roll_no}</dd><dt>Department</dt><dd>{data.department}</dd>
            <dt>Batch</dt><dd>{data.batch}</dd><dt>Semester</dt><dd>{data.semester}</dd><dt>CGPA</dt><dd className="mono">{data.cgpa?.toFixed(2)}</dd>
          </dl>
        </Card>
        <Card title="Goal and preparation">
          <div className="stack">
            <Field label="Career goal">
              <input className="input" list="roles" value={form.career_goal} onChange={(e) => setForm({ ...form, career_goal: e.target.value })} placeholder="e.g. Process Engineer" />
              <datalist id="roles">{data.role_options.map((r: Json) => <option key={r.id} value={r.title} />)}</datalist>
            </Field>
            <Field label="Preparation level for this term's exams (1–5)" hint="Used as one input to your course forecasts.">
              <div className="row">{[1, 2, 3, 4, 5].map((n) => (
                <button key={n} className={`btn sm ${form.prep_level === n ? "primary" : ""}`} onClick={() => setForm({ ...form, prep_level: n })} type="button">{n}</button>))}</div>
            </Field>
          </div>
        </Card>
      </div>
      <Card title="Interests and skills">
        <div className="grid g2">
          <TagEditor label="Interests" values={form.interests} onChange={(v) => setForm({ ...form, interests: v })} placeholder="e.g. Sustainability" />
          <TagEditor label="Skills" values={form.skills} onChange={(v) => setForm({ ...form, skills: v })} placeholder="e.g. CFD, Python (comma separated)" />
        </div>
      </Card>
      <Card title="Skills we can see" actions={<span className="small muted">From your profile, latest resume and strong course grades</span>}>
        <div className="row">{data.derived_skills.map(([s, w]: [string, number]) => (
          <span key={s} className="chip outline" title={`strength ${w}`}>{s} <span className="mono muted">{w.toFixed(1)}</span></span>))}</div>
      </Card>
    </>
  );
}
