"use client";
import { useState } from "react";
import { fmt, type Json } from "@/lib/api";
import { Card, Empty, Meter, Modal, StatusChip } from "./ui";

const NEXT: Record<string, string[]> = {
  applied: ["shortlisted", "rejected"], shortlisted: ["interview", "accepted", "rejected"], interview: ["accepted", "rejected"],
};

/** Shared by the professor portal (own postings) and the placement cell (corporate postings). */
export function ApplicantsTable({ opp, applicants, canManage, onStatus, busy }: {
  opp: Json; applicants: Json[]; canManage: boolean; busy: boolean; onStatus: (appId: number, status: string) => void;
}) {
  const [view, setView] = useState<Json>(null);
  if (!applicants.length) return <Card><Empty title="No applicants yet" line="Eligible students see this opening ranked by their match." /></Card>;
  return (
    <>
      <Card className="flush">
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>Applicant</th><th className="num">CGPA</th><th>Match</th><th>Skills</th><th>Resume</th><th>Status</th>{canManage ? <th>Move to</th> : null}</tr></thead>
            <tbody>{applicants.map((a: Json) => (
              <tr key={a.application_id}>
                <td><strong>{a.student.name}</strong><div className="small muted mono">{a.student.roll_no} · {a.student.department} · {a.student.batch}</div></td>
                <td className="num">{a.student.cgpa?.toFixed(2) ?? "—"}</td>
                <td style={{ minWidth: 120 }}><div className="row" style={{ flexWrap: "nowrap" }}><span className="mono">{a.match_pct}%</span><div style={{ flex: 1 }}><Meter value={a.match_pct} /></div></div></td>
                <td className="small"><span style={{ color: "var(--success)" }}>{a.matched_skills.slice(0, 3).join(", ")}</span>{a.missing_skills.length ? <span className="muted"> · missing {a.missing_skills.slice(0, 2).join(", ")}</span> : null}</td>
                <td>{a.resume ? <button className="btn sm ghost" onClick={() => setView(a)} type="button">ATS {a.resume.ats_score}</button> : <span className="small muted">None</span>}</td>
                <td><StatusChip status={a.status} /></td>
                {canManage ? (
                  <td><div className="row">{(NEXT[a.status] ?? []).map((s) => (
                    <button key={s} className={`btn sm ${s === "rejected" ? "ghost danger" : ""}`} disabled={busy} onClick={() => onStatus(a.application_id, s)} type="button">{fmt.title(s)}</button>))}</div></td>
                ) : null}
              </tr>))}</tbody>
          </table>
        </div>
      </Card>
      {view ? (
        <Modal title={`${view.student.name} · ${opp.title}`} onClose={() => setView(null)}>
          {view.cover_note ? <p><strong>Note:</strong> {view.cover_note}</p> : null}
          <p className="small muted">{view.resume.filename} · ATS {view.resume.ats_score}/100</p>
          <pre className="mono small" style={{ whiteSpace: "pre-wrap", background: "var(--surface-sunken)", padding: 12, borderRadius: 10, maxHeight: 360, overflow: "auto" }}>{view.resume.excerpt}</pre>
        </Modal>
      ) : null}
    </>
  );
}
