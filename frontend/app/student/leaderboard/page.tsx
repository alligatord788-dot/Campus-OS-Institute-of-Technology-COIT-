"use client";
import { useState } from "react";
import { Flame } from "lucide-react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, ErrorState, Loading, PageHead, RankPill, Stat, Tabs } from "@/components/ui";

function level(xp: number) { return xp === 0 ? 0 : xp < 15 ? 1 : xp < 30 ? 2 : xp < 50 ? 3 : 4; }

export default function Progress() {
  const { data, error } = useApi<Json>("/api/student/progress");
  const [scope, setScope] = useState<"department" | "campus">("department");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const me = data.me;
  const board = scope === "department" ? data.leaderboard_department : data.leaderboard_campus;
  return (
    <>
      <PageHead title="Progress" sub="XP comes from attendance check-ins, quizzes, interviews, resumes, applications and feedback. Rating moves with quiz and interview performance." />
      <div className="grid g4">
        <Stat label="Rating" value={Math.round(me.rating)} hint={<RankPill rating={me.rating} rank={me.rank.name} tier={me.rank.tier} />} />
        <Stat label="Next rank" value={me.rank.next ?? "—"} hint={me.rank.next_at ? `at ${me.rank.next_at}` : "Top rank reached"} />
        <Stat label="Streak" value={<span className="row"><Flame size={22} color="var(--accent)" aria-hidden />{me.streak.current}</span>} hint={`Best ${me.streak.best} days`} />
        <Stat label="Total XP" value={fmt.num(me.xp_total)} hint={`${me.tasks_done} rated tasks`} />
      </div>
      <Card title="Last 365 days">
        <div className="heatmap" role="img" aria-label={`Activity heatmap, ${me.heatmap.filter((d: Json) => d.xp > 0).length} active days in the last year`}>
          {me.heatmap.map((d: Json) => <i key={d.date} data-l={level(d.xp)} title={`${d.date}: ${d.xp} XP`} />)}
        </div>
        <div className="row small muted" style={{ marginTop: 8 }}>Less {[0, 1, 2, 3, 4].map((l) => <span key={l} className="heatmap" style={{ display: "inline-grid", gridTemplateRows: "11px" }}><i data-l={l} /></span>)} More</div>
      </Card>
      <div className="grid g3">
        <Card className="span2 flush" title={<div style={{ padding: "16px 20px 0" }}><Tabs value={scope} onChange={setScope} items={[{ value: "department", label: "Department" }, { value: "campus", label: "Campus" }]} /></div>}>
          <table className="t compact">
            <thead><tr><th className="num">#</th><th>Student</th><th>Dept</th><th>Rank</th><th className="num">Rating</th><th className="num">XP</th></tr></thead>
            <tbody>{board.map((r: Json) => (
              <tr key={r.student_id} className={r.student_id === data.my_student_id ? "sel" : ""}>
                <td className="num">{r.position}</td><td>{r.name}{r.student_id === data.my_student_id ? " (you)" : ""}</td><td>{r.department}</td>
                <td><span className="rank" data-tier={r.tier}>● {r.rank}</span></td><td className="num">{Math.round(r.rating)}</td><td className="num">{fmt.num(r.xp)}</td></tr>))}</tbody>
          </table>
        </Card>
        <Card title="Ranks and badges">
          <ul className="list small">{data.ranks.map((r: Json) => <li key={r.name} className="row between"><span>{r.name}</span><span className="mono muted">{r.from}+</span></li>)}</ul>
          <div className="row" style={{ marginTop: 12 }}>{me.badges.length ? me.badges.map((b: string) => <span key={b} className="chip accent">{fmt.title(b)}</span>) : <span className="small muted">No badges yet</span>}</div>
        </Card>
      </div>
    </>
  );
}
