"use client";
import { useState } from "react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, ErrorState, Loading, PageHead } from "@/components/ui";

export default function Audit() {
  const { data, error } = useApi<Json>("/api/admin/audit?limit=300");
  const [searchTerm, setSearchTerm] = useState("");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const rows = data.events.filter((e: Json) => !searchTerm || `${e.actor} ${e.action} ${e.target_type}`.toLowerCase().includes(searchTerm.toLowerCase()));
  return (
    <>
      <PageHead title="Audit log" sub="Every write by any role: who, what and when." actions={<input className="input" style={{ width: 260 }} placeholder="Filter by person or action" value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} aria-label="Filter" />} />
      <Card className="flush">
        <div className="table-wrap" style={{ maxHeight: 680 }}>
          <table className="t compact">
            <thead><tr><th>When</th><th>Who</th><th>Role</th><th>Action</th><th>Target</th><th>Details</th></tr></thead>
            <tbody>{rows.map((e: Json, i: number) => (
              <tr key={i}><td className="small mono">{fmt.dt(e.at)}</td><td>{e.actor ?? "—"}</td><td><span className="chip outline">{e.role}</span></td><td className="mono small">{e.action}</td>
                <td className="small">{e.target_type} #{e.target_id}</td><td className="small muted mono">{Object.entries(e.details || {}).map(([k, v]) => `${k}=${v}`).join(" ")}</td></tr>))}</tbody>
          </table>
        </div>
      </Card>
    </>
  );
}
