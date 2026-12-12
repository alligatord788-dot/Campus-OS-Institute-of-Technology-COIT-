"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { BookOpen, Mic, Sparkles } from "lucide-react";
import { post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, ErrorState, Loading, Meter, PageHead } from "@/components/ui";

export default function Careers() {
  const { data, error } = useApi<Json>("/api/student/careers");
  const { busy, run } = useAsync();
  const router = useRouter();
  const [story, setStory] = useState<Json>(null);
  const [sel, setSel] = useState(0);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const r = data.roles[sel];

  const explain = async () => { const x = await run(() => post("/api/student/careers/narrative")); if (x) setStory(x); };
  const plan = async () => { if (await run(() => post("/api/student/learning/long", { role_id: r.role_id }), "Learning path created")) router.push("/student/learning"); };

  return (
    <>
      <PageHead title="Careers" sub={`Role fit from your skills, courses and goal${data.goal ? ` (${data.goal})` : ""}.`}
        actions={<button className="btn primary" onClick={explain} disabled={busy} type="button"><Sparkles size={16} />Explain my best path</button>} />
      {story ? (
        <Card title="Your counsellor's view" actions={<AiMeta ai={story.ai} />}>
          <p>{story.narrative}</p>
          <ol style={{ margin: "10px 0 0", paddingLeft: 20 }}>{story.next_steps.map((s: string) => <li key={s}>{s}</li>)}</ol>
        </Card>
      ) : null}
      <div className="grid g3">
        <Card title="Top matches" className="flush">
          <ul className="list" style={{ padding: "0 16px" }}>
            {data.roles.map((x: Json, i: number) => (
              <li key={x.role_id}>
                <button type="button" onClick={() => setSel(i)} aria-pressed={sel === i}
                  style={{ all: "unset", cursor: "pointer", display: "block", width: "100%" }}>
                  <div className="row between"><strong style={{ color: sel === i ? "var(--primary)" : undefined }}>{x.title}</strong><span className="mono">{x.fit_pct}%</span></div>
                  <div className="small muted">{x.family}{x.goal_match ? " · matches your goal" : ""}</div>
                  <Meter value={x.fit_pct} />
                </button>
              </li>
            ))}
          </ul>
        </Card>
        <Card className="span2" title={r.title} actions={<><button className="btn sm" onClick={plan} disabled={busy} type="button"><BookOpen size={14} />8-week path</button>
          <button className="btn sm" onClick={() => router.push(`/student/interview?role=${r.role_id}`)} type="button"><Mic size={14} />Practise interview</button></>}>
          <p className="text-2">{r.summary}</p>
          <h3 style={{ margin: "16px 0 8px", fontSize: 15 }}>Skill-gap matrix</h3>
          <table className="t compact">
            <thead><tr><th>Skill</th><th className="num">Weight</th><th>Have</th><th>Need</th><th>Gap</th></tr></thead>
            <tbody>
              {[...r.have, ...r.gaps].sort((a: Json, b: Json) => b.weight - a.weight).map((s: Json) => {
                const gap = s.strength < 0.5;
                return (
                  <tr key={s.skill}><td>{s.label}</td><td className="num">{s.weight}</td>
                    <td><span className="mono small">{Math.round(s.strength * 100)}%</span></td><td className="small">Core</td>
                    <td>{gap ? <span className={`chip ${s.weight >= 3 ? "risk" : "watch"}`}>{s.weight >= 3 ? "Priority" : "Gap"}</span> : <span className="chip ok">Covered</span>}</td></tr>
                );
              })}
            </tbody>
          </table>
          <div className="grid g2" style={{ marginTop: 16 }}>
            <div><span className="label">Typical tools</span><div className="row" style={{ marginTop: 6 }}>{r.tools.map((t: string) => <span key={t} className="chip outline">{t}</span>)}</div></div>
            <div><span className="label">Entry titles</span><div className="row" style={{ marginTop: 6 }}>{r.entry_titles.map((t: string) => <span key={t} className="chip outline">{t}</span>)}</div></div>
          </div>
          {r.portfolio_signals.length ? <><h3 style={{ margin: "16px 0 6px", fontSize: 15 }}>What recruiters look for</h3><ul className="plain small">{r.portfolio_signals.map((p: string) => <li key={p}>{p}</li>)}</ul></> : null}
        </Card>
      </div>
    </>
  );
}
