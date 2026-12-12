"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useState } from "react";
import { BookOpen, Mic } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, Meter, PageHead, StatusChip } from "@/components/ui";

export default function OpportunityDetail() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: o, error, reload } = useApi<Json>(`/api/student/opportunities/${id}`);
  const { busy, run } = useAsync();
  const [note, setNote] = useState("");
  if (error) return <ErrorState error={error} notFound="Opportunity not found" />;
  if (!o) return <Loading />;
  const m = o.match;

  const apply = async () => {
    const r = await run(() => post(`/api/student/opportunities/${o.id}/apply`, { cover_note: note }), "Application sent");
    if (r) reload();
  };
  const prepare = async () => {
    const r = await run(() => post("/api/student/learning/short", { opportunity_id: o.id }), "Preparation plan created");
    if (r) router.push("/student/learning");
  };

  return (
    <>
      <PageHead title={o.title} sub={`${o.organisation} · ${o.posted_by} · ${o.location} · ${o.mode}`}
        actions={<Link className="btn ghost" href="/student/opportunities">Back to list</Link>} />
      <div className="grid g3">
        <Card className="span2" title="About this opening">
          <p style={{ whiteSpace: "pre-wrap" }}>{o.description}</p>
          <div className="divider" style={{ margin: "16px 0" }} />
          <dl className="kv">
            <dt>Type</dt><dd>{fmt.title(o.type)}</dd><dt>Stipend / CTC</dt><dd>{o.stipend_or_ctc}</dd>
            <dt>Eligible departments</dt><dd>{o.eligible_departments.length ? o.eligible_departments.join(", ") : "All"}</dd>
            <dt>Eligible batches</dt><dd>{o.eligible_batches.length ? o.eligible_batches.join(", ") : "All"}</dd>
            <dt>Minimum CGPA</dt><dd className="mono">{o.min_cgpa || "—"}</dd><dt>Deadline</dt><dd>{fmt.date(o.deadline)}</dd>
            <dt>Skills</dt><dd><div className="row">{o.skills_required.map((s: string) => <span key={s} className="chip outline">{s}</span>)}</div></dd>
          </dl>
        </Card>
        <Card title="Your match">
          <div className="stack">
            <div className="row"><span className="mono" style={{ fontSize: 32 }}>{m.match_pct}%</span>{m.eligible ? <span className="chip ok">Eligible</span> : <span className="chip risk">Not eligible</span>}</div>
            <div className="small"><div className="row between"><span>Skill fit (75%)</span><span className="mono">{Math.round(m.skill_fit * 100)}%</span></div><Meter value={m.skill_fit * 100} /></div>
            <div className="small"><div className="row between"><span>Academic fit (25%)</span><span className="mono">{Math.round(m.academic_fit * 100)}%</span></div><Meter value={m.academic_fit * 100} /></div>
            {m.reasons.length ? <ul className="plain small">{m.reasons.map((r: string) => <li key={r}>{r}</li>)}</ul> : null}
            <div className="small"><span className="label">You have</span><div className="row" style={{ marginTop: 4 }}>{m.matched_skills.length ? m.matched_skills.map((s: string) => <span key={s} className="chip ok">{s}</span>) : <span className="muted">None yet</span>}</div></div>
            <div className="small"><span className="label">Missing</span><div className="row" style={{ marginTop: 4 }}>{m.missing_skills.length ? m.missing_skills.map((s: string) => <span key={s} className="chip watch">{s}</span>) : <span className="muted">Nothing — great fit</span>}</div></div>
          </div>
        </Card>
      </div>
      <Card title="Apply">
        {o.application_status ? (
          <div className="row"><span>Your application:</span><StatusChip status={o.application_status} /><Link className="btn sm" href="/student/applications">Open tracker</Link></div>
        ) : (
          <div className="stack">
            <Field label="Short note to the poster (optional)"><textarea className="input" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Why you are interested, in two lines." /></Field>
            <div className="row">
              <button className="btn primary" disabled={busy || !m.eligible} onClick={apply} type="button">Apply with my latest resume</button>
              {!m.eligible ? <span className="small muted">You can still prepare for it below.</span> : null}
            </div>
          </div>
        )}
        <div className="divider" style={{ margin: "16px 0" }} />
        <div className="row">
          <span className="small muted">Prepare for this role:</span>
          <button className="btn sm" onClick={prepare} disabled={busy} type="button"><BookOpen size={14} />Build a prep plan</button>
          <Link className="btn sm" href={`/student/interview?opportunity=${o.id}`}><Mic size={14} />Mock interview</Link>
        </div>
      </Card>
    </>
  );
}
