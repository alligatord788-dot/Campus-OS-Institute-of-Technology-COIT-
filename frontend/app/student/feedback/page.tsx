"use client";
import { useState } from "react";
import { ShieldCheck } from "lucide-react";
import { post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, Notice, PageHead } from "@/components/ui";

const KEYS = [["clarity", "Clarity of teaching"], ["pace", "Pace (5 = just right)"], ["difficulty", "Difficulty (5 = manageable)"], ["support", "Support outside class"]];

export default function Feedback() {
  const { data, error, reload } = useApi<Json>("/api/student/feedback");
  const { busy, run } = useAsync();
  const [open, setOpen] = useState<number | null>(null);
  const [ratings, setRatings] = useState<Record<string, number>>({ clarity: 3, pace: 3, difficulty: 3, support: 3 });
  const [comment, setComment] = useState("");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;

  const submit = async () => {
    const r = await run(() => post(`/api/student/feedback/${open}`, { ratings, comment }), "Thanks — your feedback was recorded anonymously");
    if (r) { setOpen(null); setComment(""); reload(); }
  };
  return (
    <>
      <PageHead title="Course feedback" sub="One anonymous response per course each term." />
      <Notice><ShieldCheck size={16} style={{ verticalAlign: -3 }} aria-hidden /> {data.privacy}</Notice>
      <div className="grid g3">
        {data.courses.map((c: Json) => (
          <Card key={c.offering_id} title={<div><h3>{c.code}</h3><span className="small muted">{c.title}</span></div>}>
            {c.submitted ? <span className="chip ok">Submitted</span> : open === c.offering_id ? (
              <div className="stack">
                {KEYS.map(([k, label]) => (
                  <Field key={k} label={label}>
                    <div className="row">{[1, 2, 3, 4, 5].map((n) => <button key={n} className={`btn sm ${ratings[k] === n ? "primary" : ""}`} onClick={() => setRatings({ ...ratings, [k]: n })} type="button" aria-label={`${label} ${n}`}>{n}</button>)}</div>
                  </Field>
                ))}
                <Field label="Comment (optional)" hint="Please don't include names."><textarea className="input" value={comment} maxLength={1000} onChange={(e) => setComment(e.target.value)} /></Field>
                <div className="row"><button className="btn primary" disabled={busy} onClick={submit} type="button">Submit anonymously</button><button className="btn ghost" onClick={() => setOpen(null)} type="button">Cancel</button></div>
              </div>
            ) : <button className="btn" onClick={() => setOpen(c.offering_id)} type="button">Give feedback</button>}
          </Card>
        ))}
      </div>
    </>
  );
}
