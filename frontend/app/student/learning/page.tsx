"use client";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { MessagesSquare, Trash2, Wand2 } from "lucide-react";
import { del, fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, ErrorState, Field, Loading, PageHead, Tabs } from "@/components/ui";

const LENGTHS = [7, 14, 30, 60];

export default function Learning() {
  const router = useRouter();
  const { data, error, reload } = useApi<Json>("/api/student/learning");
  const { data: opts } = useApi<Json>("/api/student/learning/options");
  const { data: car } = useApi<Json>("/api/student/careers");
  const { busy, run } = useAsync();
  const [goal, setGoal] = useState<"course" | "track" | "topic">("course");
  const [offering, setOffering] = useState("");
  const [track, setTrack] = useState("SQL");
  const [topic, setTopic] = useState("");
  const [picked, setPicked] = useState<string[]>([]);
  const [days, setDays] = useState(14);
  const [hours, setHours] = useState(8);
  const [focus, setFocus] = useState<string[]>(["theory", "practice"]);
  const [level, setLevel] = useState("intermediate");
  const [notes, setNotes] = useState("");
  const [role, setRole] = useState("");

  const topics: string[] = useMemo(() => {
    if (!opts) return [];
    if (goal === "course") return opts.courses.find((c: Json) => String(c.offering_id) === offering)?.topics ?? [];
    if (goal === "track") return opts.tracks.find((t: Json) => t.name === track)?.topics ?? [];
    return [];
  }, [opts, goal, offering, track]);
  useEffect(() => { setPicked(topics); }, [topics]);
  useEffect(() => { if (opts?.courses?.length && !offering) setOffering(String(opts.courses[0].offering_id)); }, [opts, offering]);

  if (error) return <ErrorState error={error} />;
  const toggle = (arr: string[], v: string) => (arr.includes(v) ? arr.filter((x) => x !== v) : [...arr, v]);

  const create = async () => {
    const body: Json = { goal_type: goal, days, hours_per_week: hours, focus, level, notes, subtopics: goal === "topic" ? [] : picked };
    if (goal === "course") body.offering_id = Number(offering);
    if (goal === "track") body.track = track;
    if (goal === "topic") body.topic = topic;
    const r = await run(() => post<Json>("/api/student/learning/custom", body), "Your plan is ready");
    if (r) router.push(`/student/learning/${r.path_id}`);
  };
  const long = async () => { const r = await run(() => post<Json>("/api/student/learning/long", { role_id: role }), "Path created"); if (r) router.push(`/student/learning/${r.path_id}`); };
  const remove = async (p: Json) => { if (window.confirm(`Delete the plan “${p.title}”?`) && await run(() => del(`/api/student/learning/${p.path_id}`), "Plan deleted")) reload(); };
  const ready = focus.length > 0 && (goal === "topic" ? topic.trim().length >= 2 : picked.length > 0 && (goal !== "course" || !!offering));

  return (
    <>
      <PageHead title="Learning paths" sub="Make a plan that fits your goal and your time: revise a course for the exam, prepare SQL or DSA for an online test, or learn anything new." />
      <div className="grid g3" style={{ alignItems: "start" }}>
        <Card className="span2" title={<h3><Wand2 size={17} aria-hidden /> Build your plan</h3>}>
          <div className="stack">
            <Tabs value={goal} onChange={setGoal} items={[{ value: "course", label: "A course I'm taking" }, { value: "track", label: "Placement prep" }, { value: "topic", label: "Something else" }]} />
            {goal === "course" ? (
              <Field label="Course"><select className="input" value={offering} onChange={(e) => setOffering(e.target.value)}>
                {opts?.courses?.map((c: Json) => <option key={c.offering_id} value={c.offering_id}>{c.code} · {c.title}</option>)}</select></Field>
            ) : goal === "track" ? (
              <Field label="Track"><select className="input" value={track} onChange={(e) => setTrack(e.target.value)}>
                {opts?.tracks?.map((t: Json) => <option key={t.name}>{t.name}</option>)}</select></Field>
            ) : (
              <Field label="What do you want to learn?" hint="For example: Power BI, GATE thermodynamics, ANSYS Fluent basics">
                <input className="input" value={topic} onChange={(e) => setTopic(e.target.value)} maxLength={120} /></Field>
            )}
            {topics.length ? (
              <Field label="Topics to cover" hint="Untick what you already know.">
                <div className="row">{topics.map((t) => (
                  <button key={t} type="button" className={`chip ${picked.includes(t) ? "primary" : "outline"}`} style={{ cursor: "pointer" }} aria-pressed={picked.includes(t)} onClick={() => setPicked(toggle(picked, t))}>{t}</button>))}</div>
              </Field>
            ) : null}
            <div className="grid g2">
              <Field label="How long?">
                <div className="row">
                  {LENGTHS.map((d) => <button key={d} type="button" className={`chip ${days === d ? "primary" : "outline"}`} style={{ cursor: "pointer" }} aria-pressed={days === d} onClick={() => setDays(d)}>{d} days</button>)}
                  <input className="input" style={{ width: 80, height: 28 }} inputMode="numeric" aria-label="Custom number of days" value={days} onChange={(e) => setDays(Math.max(3, Math.min(120, Number(e.target.value.replace(/\D/g, "")) || 3)))} />
                </div>
              </Field>
              <Field label={`Time you can give: ${hours} hours a week`}>
                <input type="range" min={1} max={40} value={hours} onChange={(e) => setHours(Number(e.target.value))} aria-label="Hours per week" />
              </Field>
            </div>
            <Field label="What should the plan focus on?">
              <div className="row">{opts?.focus?.map((f: Json) => (
                <button key={f.id} type="button" className={`chip ${focus.includes(f.id) ? "primary" : "outline"}`} style={{ cursor: "pointer" }} aria-pressed={focus.includes(f.id)} onClick={() => setFocus(toggle(focus, f.id))}>{f.label}</button>))}</div>
            </Field>
            <div className="grid g2">
              <Field label="Your level"><select className="input" value={level} onChange={(e) => setLevel(e.target.value)}>
                <option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option></select></Field>
              <Field label="Anything else? (optional)"><input className="input" value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={400} placeholder="e.g. exam on 16 Dec, weak in numericals" /></Field>
            </div>
            <div className="row"><button className="btn primary lg" disabled={busy || !ready} onClick={create} type="button">{busy ? "Making your plan…" : "Make my plan"}</button></div>
          </div>
        </Card>
        <div className="stack">
          <Card title="Prepare for a role">
            <p className="small text-2" style={{ marginBottom: 10 }}>An 8-week path that closes the skill gaps between your profile and a career.</p>
            <div className="stack tight">
              <select className="input" value={role} onChange={(e) => setRole(e.target.value)} aria-label="Role">
                <option value="">Choose a role…</option>{car?.roles?.map((r: Json) => <option key={r.role_id} value={r.role_id}>{r.title} ({r.fit_pct}% fit)</option>)}</select>
              <button className="btn" disabled={busy || !role} onClick={long} type="button">Create role path</button>
            </div>
          </Card>
          <Card title="How plans work">
            <ul className="plain small text-2">
              <li>Each plan has its own study chat that knows your goal.</li>
              <li>Course plans can answer from your course materials.</li>
              <li>Tick tasks as you go; quizzes add to your study streak.</li>
            </ul>
          </Card>
        </div>
      </div>

      <h2 style={{ marginTop: 8 }}>Your plans</h2>
      {!data ? <Loading /> : data.paths.length === 0 ? <Card><Empty title="No plans yet" line="Build your first plan above." /></Card> : (
        <div className="plan-grid">
          {data.paths.map((p: Json) => (
            <article key={p.path_id} className="card plan-card">
              <p className="small muted">{p.settings ? `${p.settings.days} days · ${p.settings.hours_per_week} h/week` : p.horizon === "short" ? "Short plan" : "8-week path"} · {fmt.date(p.created_at)}</p>
              <h3 className="serif">{p.title}</h3>
              <p className="small text-2">{p.summary}</p>
              <div className="row between" style={{ marginTop: "auto" }}>
                <div className="row"><AiMeta ai={p.ai} />{p.best_quiz !== null && p.best_quiz !== undefined ? <span className="chip ok">Quiz {p.best_quiz}%</span> : null}</div>
                <div className="row" style={{ flexWrap: "nowrap" }}>
                  <button className="btn sm ghost icon-btn" onClick={() => remove(p)} aria-label={`Delete ${p.title}`} type="button"><Trash2 size={15} /></button>
                  <Link className="btn sm primary" href={`/student/learning/${p.path_id}`}><MessagesSquare size={14} />Open and study</Link>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
