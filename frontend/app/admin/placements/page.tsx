"use client";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Bars, Card, ErrorState, Loading, PageHead } from "@/components/ui";

function rate(a: number, b: number) { return b ? `${Math.round((100 * a) / b)}%` : "—"; }

export default function Placements() {
  const { data, error } = useApi<Json>("/api/admin/placement/funnel");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading />;
  const st: string[] = data.stages;
  const o = data.overall;
  const table = (title: string, rows: Record<string, Json>) => (
    <Card title={title} className="flush">
      <table className="t compact">
        <thead><tr><th>{title.includes("company") ? "Company" : "Department"}</th>{st.map((s) => <th key={s} className="num">{fmt.title(s)}</th>)}<th className="num">Offer rate</th></tr></thead>
        <tbody>{Object.entries(rows).map(([k, v]) => <tr key={k}><td>{k}</td>{st.map((s) => <td key={s} className="num">{v[s]}</td>)}<td className="num">{rate(v.accepted, v.applied)}</td></tr>)}</tbody>
      </table>
    </Card>
  );
  return (
    <>
      <PageHead title="Placement funnel" sub="Built from every application status change. Corporate drives only." />
      <Card title="Overall">
        <Bars data={st.map((s, i) => ({ label: `${fmt.title(s)}${i ? ` (${rate(o[s], o[st[i - 1]])})` : ""}`, value: o[s], tone: i === st.length - 1 ? "var(--accent)" : undefined }))} />
      </Card>
      <div className="grid g2">{table("By department", data.by_department)}{table("By company", data.by_company)}</div>
    </>
  );
}
