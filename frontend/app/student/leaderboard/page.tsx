"use client";
import { useState } from "react";
import { Flame, Plus } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, Meter, Modal, PageHead, StatusChip, Tabs } from "@/components/ui";

const AREAS = [
  { value: "overall", label: "Overall" }, { value: "academic", label: "Academics" }, { value: "technical", label: "Technical & research" },
  { value: "sports", label: "Sports" }, { value: "cultural", label: "Cultural" }, { value: "leadership", label: "Leadership & service" },
] as const;
type Area = (typeof AREAS)[number]["value"];
const KINDS: Record<string, { value: string; label: string }[]> = {
  technical: [{ value: "hackathon", label: "Hackathon or design contest" }, { value: "paper_conf", label: "Conference paper" }, { value: "paper_journal", label: "Journal paper" },
    { value: "patent", label: "Patent filed" }, { value: "research_intern", label: "Research or industry internship" }, { value: "club_project", label: "Club project shipped" }, { value: "open_source", label: "Merged open-source contribution" }],
  leadership: [{ value: "secretary", label: "Club secretary / coordinator" }, { value: "fest_core", label: "Fest core team" }, { value: "class_rep", label: "Class representative" },
    { value: "nss_ncc", label: "NSS / NCC – 100 hours" }, { value: "mentor", label: "First-year mentor" }, { value: "captain", label: "Team captain" }],
};

function level(xp: number) { return xp === 0 ? 0 : xp < 15 ? 1 : xp < 30 ? 2 : xp < 50 ? 3 : 4; }

function Claim({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const [achievementForm, setAchievementForm] = useState<Json>({ category: "sports", kind: "", title: "", level: "institute", result: "participation", occurred_on: "", evidence: "" });
  const { busy, run } = useAsync();
  const competition = achievementForm.category === "sports" || achievementForm.category === "cultural" || achievementForm.kind === "hackathon";
  const submit = async () => {
    const body = { ...achievementForm, title: achievementForm.title || KINDS[achievementForm.category]?.find((k) => k.value === achievementForm.kind)?.label || "" };
    if (await run(() => post("/api/student/activities", body), "Sent to Student Affairs for verification")) { onDone(); onClose(); }
  };
  return (
    <Modal title="Add an achievement" onClose={onClose}>
      <p className="small text-2">Student Affairs checks your proof before the points count. Academics are scored automatically from your grades and attendance.</p>
      <div className="grid g2">
        <Field label="Area"><select className="input" value={achievementForm.category} onChange={(e) => setAchievementForm({ ...achievementForm, category: e.target.value, kind: "" })}>
          <option value="sports">Sports</option><option value="cultural">Cultural</option><option value="technical">Technical & research</option><option value="leadership">Leadership & service</option></select></Field>
        {KINDS[achievementForm.category] ? (
          <Field label="Type"><select className="input" value={achievementForm.kind} onChange={(e) => setAchievementForm({ ...achievementForm, kind: e.target.value })}>
            <option value="">Choose…</option>{KINDS[achievementForm.category].map((k) => <option key={k.value} value={k.value}>{k.label}</option>)}</select></Field>
        ) : <Field label="Event"><input className="input" value={achievementForm.title} onChange={(e) => setAchievementForm({ ...achievementForm, title: e.target.value })} placeholder="e.g. Basketball, Battle of bands" /></Field>}
      </div>
      {KINDS[achievementForm.category] ? <Field label="Title"><input className="input" value={achievementForm.title} onChange={(e) => setAchievementForm({ ...achievementForm, title: e.target.value })} placeholder="Name of the event, paper or role" /></Field> : null}
      {competition ? (
        <div className="grid g2">
          <Field label="Level"><select className="input" value={achievementForm.level} onChange={(e) => setAchievementForm({ ...achievementForm, level: e.target.value })}>
            <option value="institute">Institute</option><option value="inter_institute">Inter-institute</option><option value="national">National</option><option value="international">International</option></select></Field>
          <Field label="Result"><select className="input" value={achievementForm.result} onChange={(e) => setAchievementForm({ ...achievementForm, result: e.target.value })}>
            <option value="participation">Participation</option><option value="bronze">Third place</option><option value="silver">Second place</option><option value="gold">First place</option></select></Field>
        </div>
      ) : null}
      <div className="grid g2">
        <Field label="Date"><input className="input" type="date" value={achievementForm.occurred_on} max="2026-12-12" onChange={(e) => setAchievementForm({ ...achievementForm, occurred_on: e.target.value })} /></Field>
        <Field label="Proof" hint="Certificate number or result link"><input className="input" value={achievementForm.evidence} onChange={(e) => setAchievementForm({ ...achievementForm, evidence: e.target.value })} /></Field>
      </div>
      <div className="row"><button className="btn primary" disabled={busy || !achievementForm.occurred_on || achievementForm.evidence.length < 5 || (!achievementForm.title && !achievementForm.kind) || (!!KINDS[achievementForm.category] && !achievementForm.kind)} onClick={submit} type="button">Send for verification</button></div>
    </Modal>
  );
}

export default function Progress() {
  const { data, error, reload } = useApi<Json>("/api/student/progress");
  const [area, setArea] = useState<Area>("overall");
  const [dept, setDept] = useState<string>("mine");
  const [batch, setBatch] = useState("");
  const [claim, setClaim] = useState(false);
  const deptId = area === "academic" ? (dept === "mine" ? data?.my_department_id : dept === "all" ? "" : dept) : "";
  const { data: board } = useApi<Json>(data ? `/api/student/leaderboard?area=${area}${deptId ? `&department_id=${deptId}` : ""}${batch ? `&batch=${batch}` : ""}` : null);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;
  const me = data.me;
  const rules = data.rules;
  return (
    <>
      <PageHead title="Progress and campus score" sub="One score for how well you balance studies, technical work, sports, culture and service. Academics carry the most weight."
        actions={<button className="btn" onClick={() => setClaim(true)} type="button"><Plus size={15} />Add an achievement</button>} />

      <div className="score-hero card">
        <div className="score-main">
          <span className="label">Campus score</span>
          <span className="serif score-big">{me.score}<small>/1000</small></span>
          <span className="rank" data-tier={me.rank.tier} style={{ fontWeight: 700 }}>{me.rank.name}</span>
          <span className="small muted">{me.rank.next ? `${me.rank.next_at - me.score} points to ${me.rank.next}` : "Top rank"}</span>
          <span className="small muted">#{data.positions.overall.position} of {data.positions.overall.of} in the institute · #{data.positions.academic.position} of {data.positions.academic.of} in {me.department} academics</span>
        </div>
        <div className="score-areas">
          {rules.weights.map((w: Json) => (
            <div key={w.area} className="area-row">
              <div className="row between small"><span><strong>{w.label}</strong> <span className="muted">· weight {w.weight}%</span></span><span className="mono">{me.areas[w.area]}/100</span></div>
              <Meter value={me.areas[w.area]} tone={w.area === "academic" ? undefined : "accent"} />
            </div>
          ))}
          <p className="small muted">Academics: CGPA {me.academic_parts.cgpa}/70, attendance {me.academic_parts.attendance}/20, steady study {me.academic_parts.study}/10 · <Flame size={12} color="var(--accent)" aria-hidden /> {data.streak.current}-day streak</p>
        </div>
      </div>

      <div className="grid g3" style={{ alignItems: "start" }}>
        <Card className="span2 flush" title={
          <div className="stack tight" style={{ width: "100%" }}>
            <Tabs value={area} onChange={setArea} items={AREAS.map((a) => ({ value: a.value, label: a.label }))} />
            <div className="row small">
              {area === "academic" ? (
                <select className="input" style={{ width: 200, height: 32 }} value={dept} onChange={(e) => setDept(e.target.value)} aria-label="Department">
                  <option value="mine">My department ({me.department})</option><option value="all">All departments</option>
                  {data.departments.map((d: Json) => <option key={d.id} value={d.id}>{d.code}</option>)}
                </select>
              ) : <span className="muted">Institute-wide ranking: {area === "overall" ? "all areas, weighted" : "departments don't matter here"}</span>}
              <select className="input" style={{ width: 150, height: 32 }} value={batch} onChange={(e) => setBatch(e.target.value)} aria-label="Batch">
                <option value="">All batches</option>{[2023, 2024, 2025, 2026].map((b) => <option key={b} value={b}>Batch {b}</option>)}
              </select>
            </div>
          </div>}>
          {!board ? <Loading /> : (
            <table className="t compact">
              <thead><tr><th className="num">#</th><th>Student</th><th>Dept</th><th>Batch</th><th>Rank</th><th className="num">{area === "overall" ? "Score" : "Area score"}</th></tr></thead>
              <tbody>
                {board.rows.map((r: Json) => (
                  <tr key={r.student_id} className={r.student_id === me.student_id ? "sel" : ""}>
                    <td className="num">{r.position}</td><td>{r.name}{r.student_id === me.student_id ? " (you)" : ""}</td><td>{r.department}</td><td>{r.batch}</td>
                    <td><span className="rank" data-tier={r.tier}>{r.rank}</span></td><td className="num">{area === "overall" ? r.score : r.value}</td>
                  </tr>))}
                {board.me && !board.rows.some((r: Json) => r.student_id === me.student_id) ? (
                  <tr className="sel"><td className="num">{board.me.position}</td><td>{board.me.name} (you)</td><td>{board.me.department}</td><td>{board.me.batch}</td>
                    <td><span className="rank" data-tier={board.me.tier}>{board.me.rank}</span></td><td className="num">{area === "overall" ? board.me.score : board.me.value}</td></tr>
                ) : null}
              </tbody>
            </table>
          )}
        </Card>

        <div className="stack">
          <Card title="How points are earned">
            <div className="stack" style={{ gap: 12 }}>
              <div><h4>Academics (scored automatically)</h4>
                <ul className="plain small">{rules.academic.map((r: Json) => <li key={r.item}><strong>{r.item}</strong> — {r.detail}</li>)}</ul></div>
              <div><h4>Sports and cultural competitions</h4>
                <table className="t compact rules">
                  <thead><tr><th>Level</th><th className="num">Took part</th><th className="num">3rd</th><th className="num">2nd</th><th className="num">1st</th></tr></thead>
                  <tbody>{rules.competition.map((c: Json) => <tr key={c.level}><td>{c.level}</td><td className="num">{c.Participation}</td><td className="num">{c["Third place"]}</td><td className="num">{c["Second place"]}</td><td className="num">{c["First place"]}</td></tr>)}</tbody>
                </table></div>
              <div><h4>Technical and research</h4>
                <ul className="plain small">{rules.technical.map((r: Json) => <li key={r.item}>{r.item}: <strong>{r.points}</strong></li>)}</ul></div>
              <div><h4>Leadership and service</h4>
                <ul className="plain small">{rules.leadership.map((r: Json) => <li key={r.item}>{r.item}: <strong>{r.points}</strong></li>)}</ul></div>
              <ul className="plain small muted">{rules.notes.map((n: string) => <li key={n}>{n}</li>)}</ul>
            </div>
          </Card>
          <Card title="Ranks">
            <ul className="list small">{data.ranks.map((r: Json) => <li key={r.name} className="row between"><span className="rank" data-tier={r.tier}>{r.name}</span><span className="muted">{r.from}+</span></li>)}</ul>
          </Card>
        </div>
      </div>

      <div className="grid g2" style={{ alignItems: "start" }}>
        <Card title="Your achievements" className="flush">
          <table className="t compact">
            <thead><tr><th>Achievement</th><th>Area</th><th>Level</th><th className="num">Points</th><th>Status</th></tr></thead>
            <tbody>{data.activities.map((a: Json) => (
              <tr key={a.id}><td>{a.title}<div className="small muted">{fmt.date(a.date)} · {a.result}</div></td><td className="small">{fmt.title(a.category)}</td>
                <td className="small">{a.level}</td><td className="num">{a.points}</td><td><StatusChip status={a.status} /></td></tr>))}</tbody>
          </table>
        </Card>
        <Card title="Study activity, last 6 months">
          <div className="heatmap" role="img" aria-label={`Study activity heatmap, ${data.heatmap.slice(-182).filter((d: Json) => d.xp > 0).length} active days`}>
            {data.heatmap.slice(-182).map((d: Json) => <i key={d.date} data-l={level(d.xp)} title={`${d.date}: ${d.xp} XP`} />)}
          </div>
          <p className="small muted" style={{ marginTop: 8 }}>Reading notes, asking the tutor, quizzes and mock interviews count towards your study streak and the steady-study part of academics.</p>
        </Card>
      </div>
      {claim ? <Claim onClose={() => setClaim(false)} onDone={reload} /> : null}
    </>
  );
}
