"use client";
import { useState } from "react";
import { Check, X } from "lucide-react";
import { fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, Empty, ErrorState, Loading, PageHead, StatusChip, Tabs } from "@/components/ui";

export default function Activities() {
  const [status, setStatus] = useState<"pending" | "verified" | "rejected" | "all">("pending");
  const { data, error, reload } = useApi<Json>(`/api/admin/activities?status=${status}`);
  const { busy, run } = useAsync();
  if (error) return <ErrorState error={error} />;
  const decide = async (id: number, decision: "verified" | "rejected") => {
    if (await run(() => post(`/api/admin/activities/${id}/decide`, { decision }), decision === "verified" ? "Verified: the points now count" : "Rejected")) reload();
  };
  return (
    <>
      <PageHead title="Activities and awards" sub="Students claim sports, cultural, technical and leadership achievements with proof. Verified claims add to their campus score." />
      <Tabs value={status} onChange={setStatus} items={[
        { value: "pending", label: `Waiting for a decision${data?.counts?.pending ? ` (${data.counts.pending})` : ""}` },
        { value: "verified", label: "Verified" }, { value: "rejected", label: "Rejected" }, { value: "all", label: "All" }]} />
      {!data ? <Loading /> : data.items.length === 0 ? <Card><Empty title="Nothing here" line="New claims from students will appear here." /></Card> : (
        <Card className="flush">
          <table className="t">
            <thead><tr><th>Student</th><th>Achievement</th><th>Area</th><th>Level and result</th><th className="num">Points</th><th>Proof</th><th>Status</th><th /></tr></thead>
            <tbody>{data.items.map((a: Json) => (
              <tr key={a.id}>
                <td><strong>{a.student}</strong><div className="small muted">{a.roll_no} · {a.department}</div></td>
                <td>{a.title}<div className="small muted">{fmt.date(a.date)}</div></td>
                <td className="small">{fmt.title(a.category)}</td><td className="small">{a.level} · {a.result}</td>
                <td className="num">{a.points}</td><td className="small" style={{ maxWidth: 220 }}>{a.evidence || "—"}</td>
                <td><StatusChip status={a.status} /></td>
                <td>{a.status === "pending" ? (
                  <div className="row" style={{ flexWrap: "nowrap" }}>
                    <button className="btn sm" disabled={busy} onClick={() => decide(a.id, "verified")} type="button"><Check size={14} />Verify</button>
                    <button className="btn sm ghost danger" disabled={busy} onClick={() => decide(a.id, "rejected")} type="button"><X size={14} />Reject</button>
                  </div>) : null}</td>
              </tr>))}</tbody>
          </table>
        </Card>
      )}
      {data ? (
        <Card title="Points table (as shown to students)">
          <div className="grid g2">
            <table className="t compact rules">
              <thead><tr><th>Competition level</th><th className="num">Took part</th><th className="num">3rd</th><th className="num">2nd</th><th className="num">1st</th></tr></thead>
              <tbody>{data.rules.competition.map((c: Json) => <tr key={c.level}><td>{c.level}</td><td className="num">{c.Participation}</td><td className="num">{c["Third place"]}</td><td className="num">{c["Second place"]}</td><td className="num">{c["First place"]}</td></tr>)}</tbody>
            </table>
            <ul className="plain small">
              {data.rules.weights.map((w: Json) => <li key={w.area}><strong>{w.label}</strong>: {w.weight}% of the campus score</li>)}
              {data.rules.notes.map((n: string) => <li key={n} className="muted">{n}</li>)}
            </ul>
          </div>
        </Card>
      ) : null}
    </>
  );
}
