"use client";
import { useParams } from "next/navigation";
import { useState } from "react";
import { RefreshCw, ShieldCheck } from "lucide-react";
import { api, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { AiMeta, Card, Empty, Loading, Meter } from "@/components/ui";

const LABEL: Record<string, string> = { clarity: "Clarity", pace: "Pace", difficulty: "Difficulty", support: "Support" };

export default function CourseFeedback() {
  const { id } = useParams<{ id: string }>();
  const { data, setData } = useApi<Json>(`/api/faculty/courses/${id}/feedback`);
  const { busy, run } = useAsync();
  const [showAll, setShowAll] = useState(false);
  if (!data) return <Loading />;
  if (!data.released) {
    return (
      <Card>
        <Empty title={`Needs ${data.min_k} responses`} line={data.message}
          action={<div style={{ width: 240 }}><Meter value={data.n_responses} max={data.min_k} /><p className="small muted mono" style={{ marginTop: 6 }}>{data.n_responses}/{data.min_k}</p></div>} />
      </Card>
    );
  }
  const s = data.summary;
  const sent = data.sentiment;
  const n = data.n_responses;
  const regen = async () => { const r = await run(() => api(`/api/faculty/courses/${id}/feedback?regenerate=true`), "Summary refreshed"); if (r) setData(r); };
  return (
    <div className="stack">
      <p className="small muted"><ShieldCheck size={14} style={{ verticalAlign: -2 }} aria-hidden /> {n} anonymous responses. Responses are stored without any student identifier.</p>
      <div className="grid g2">
        <Card title="Ratings (out of 5)">
          <div className="stack tight">{Object.entries(data.avg_ratings).map(([k, v]) => (
            <div key={k} className="small"><div className="row between"><span>{LABEL[k] ?? k}</span><span className="mono">{(v as number).toFixed(2)}</span></div><Meter value={v as number} max={5} /></div>))}</div>
        </Card>
        <Card title="Sentiment">
          <div className="stack tight">
            {[["positive", "ok", "var(--success)"], ["mixed", "watch", "var(--warning)"], ["negative", "risk", "var(--danger)"]].map(([k, cls, col]) => (
              <div key={k} className="small"><div className="row between"><span className={`chip ${cls}`}>{k}</span><span className="mono">{sent[k] ?? 0}</span></div>
                <div className="meter"><i style={{ width: `${((sent[k] ?? 0) / n) * 100}%`, background: col }} /></div></div>))}
          </div>
          <p className="small muted" style={{ marginTop: 8 }}>Scored locally with VADER; no comment leaves the server for this step.</p>
        </Card>
      </div>
      <Card title="AI summary" actions={<><AiMeta ai={{ provider: data.summary_meta.model.split(":")[0], model: data.summary_meta.model, degraded: data.summary_meta.degraded }} />
        <button className="btn sm ghost" onClick={regen} disabled={busy} type="button"><RefreshCw size={14} />Refresh</button></>}>
        <p style={{ marginBottom: 12 }}><strong>{s.one_line}</strong></p>
        <div className="grid g3">
          <div><span className="label">Students struggle with</span><ul className="plain small" style={{ marginTop: 6 }}>{s.struggles.map((x: string) => <li key={x}>{x}</li>)}</ul></div>
          <div><span className="label">Students appreciate</span><ul className="plain small" style={{ marginTop: 6 }}>{s.appreciations.map((x: string) => <li key={x}>{x}</li>)}</ul></div>
          <div><span className="label">Teaching suggestions</span><ol className="small" style={{ margin: "6px 0 0", paddingLeft: 18 }}>{s.suggestions.map((x: string) => <li key={x}>{x}</li>)}</ol></div>
        </div>
      </Card>
      <Card title="Comments" actions={<button className="btn sm ghost" onClick={() => setShowAll(!showAll)} type="button">{showAll ? "Show fewer" : `Show all ${data.comments.length}`}</button>}>
        <ul className="list small">{(showAll ? data.comments : data.comments.slice(0, 5)).map((c: string, i: number) => <li key={i}>“{c}”</li>)}</ul>
      </Card>
    </div>
  );
}
