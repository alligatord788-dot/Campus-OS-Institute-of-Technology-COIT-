"use client";
import Link from "next/link";
import { useState } from "react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, Empty, ErrorState, Loading, Meter, PageHead, StatusChip, Tabs } from "@/components/ui";

export default function Opportunities() {
  const [view, setView] = useState<"campus" | "corporate">("campus");
  const { data, error } = useApi<Json>(`/api/student/opportunities?view=${view}`, [view]);
  return (
    <>
      <PageHead title="Opportunities" sub="Ranked by match: 75% skill fit + 25% academic fit, after eligibility checks."
        actions={<Link className="btn" href="/student/applications">My applications</Link>} />
      <Tabs value={view} onChange={setView} items={[{ value: "campus", label: "On campus (research, lab, TA)" }, { value: "corporate", label: "Corporate (internships, jobs)" }]} />
      {error ? <ErrorState error={error} /> : !data ? <Loading /> : data.opportunities.length === 0 ? <Card><Empty title="No open listings" /></Card> : (
        <div className="grid g2">
          {data.opportunities.map((o: Json) => (
            <Card key={o.id} className={o.match.eligible ? "" : ""}>
              <div className="stack">
                <div className="row between" style={{ alignItems: "flex-start", flexWrap: "nowrap" }}>
                  <div>
                    <Link href={`/student/opportunities/${o.id}`}><h3>{o.title}</h3></Link>
                    <div className="small muted">{o.organisation} · {o.posted_by}</div>
                  </div>
                  <div style={{ textAlign: "right" }}>
                    <div className="mono" style={{ fontSize: 22 }}>{o.match.match_pct}%</div>
                    <div className="small muted">match</div>
                  </div>
                </div>
                <Meter value={o.match.match_pct} tone={o.match.eligible ? undefined : "warn"} />
                <div className="row small">
                  <span className="chip outline">{fmt.title(o.type.replace("campus_", "").replace("corporate_", ""))}</span>
                  <span className="chip outline">{o.stipend_or_ctc}</span><span className="chip outline">{o.mode}</span>
                  {o.credit_option ? <span className="chip info">Credit option</span> : null}
                  <span className="muted">Closes {fmt.date(o.deadline)}</span>
                </div>
                {!o.match.eligible ? <p className="small" style={{ color: "var(--warning)" }}>Not eligible: {o.match.reasons.join("; ")}</p> : (
                  <p className="small text-2">You have {o.match.matched_skills.length} of {o.skills_required.length} skills{o.match.missing_skills.length ? ` · missing ${o.match.missing_skills.slice(0, 3).join(", ")}` : ""}</p>
                )}
                <div className="row">
                  {o.application_status ? <StatusChip status={o.application_status} /> : null}
                  <span className="spacer" />
                  <Link className="btn sm" href={`/student/opportunities/${o.id}`}>{o.application_status ? "View" : "View & apply"}</Link>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
      <p className="small muted">Corporate listings are fictional companies created for this demo.</p>
    </>
  );
}
