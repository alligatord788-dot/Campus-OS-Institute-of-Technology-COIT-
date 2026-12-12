"use client";
import Link from "next/link";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Empty, ErrorState, Loading, PageHead, StatusChip } from "@/components/ui";

const STAGES = ["applied", "shortlisted", "interview", "accepted"];

export default function Applications() {
  const { data, error, reload } = useApi<Json>("/api/student/applications");
  const { busy, run } = useAsync();
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const withdraw = async (id: number) => { if (await run(() => post(`/api/student/applications/${id}/withdraw`), "Application withdrawn")) reload(); };
  return (
    <>
      <PageHead title="My applications" sub="Every status change by a professor or the placement cell appears here." />
      {data.applications.length === 0 ? <Card><Empty title="No applications yet" action={<Link className="btn" href="/student/opportunities">Browse openings</Link>} /></Card> : null}
      {data.applications.map((a: Json) => {
        const reached = new Set(a.timeline.map((t: Json) => t.to));
        const ended = ["rejected", "withdrawn"].includes(a.status);
        return (
          <Card key={a.application_id} title={<div><Link href={`/student/opportunities/${a.opportunity.id}`}><h3>{a.opportunity.title}</h3></Link>
            <span className="small muted">{a.opportunity.organisation} · applied {fmt.date(a.applied_at)} · match <span className="mono">{a.match_pct}%</span></span></div>}
            actions={<><StatusChip status={a.status} />{!ended && a.status !== "accepted" ? <button className="btn sm ghost danger" disabled={busy} onClick={() => withdraw(a.application_id)} type="button">Withdraw</button> : null}</>}>
            <ol className="row" style={{ listStyle: "none", padding: 0, margin: 0, gap: 6 }} aria-label="Progress">
              {STAGES.map((s, i) => (
                <li key={s} className="row" style={{ gap: 6 }}>
                  <span className={`chip ${reached.has(s) || a.status === s ? "primary" : "outline"}`}>{fmt.title(s)}</span>
                  {i < STAGES.length - 1 ? <span className="muted" aria-hidden>→</span> : null}
                </li>
              ))}
              {ended ? <li><span className="chip risk">{fmt.title(a.status)}</span></li> : null}
            </ol>
            <ul className="list small" style={{ marginTop: 10 }}>
              {a.timeline.map((t: Json, i: number) => (
                <li key={i} className="row"><span className="mono muted">{fmt.dt(t.at)}</span><span>{t.from ? `${fmt.title(t.from)} → ` : ""}<strong>{fmt.title(t.to)}</strong></span>{t.note ? <span className="muted">· {t.note}</span> : null}</li>
              ))}
            </ul>
          </Card>
        );
      })}
    </>
  );
}
