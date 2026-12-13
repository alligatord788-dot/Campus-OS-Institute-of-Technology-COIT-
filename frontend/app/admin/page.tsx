"use client";
import Link from "next/link";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, ErrorState, Loading, PageHead } from "@/components/ui";

const tip = { background: "var(--surface-2)", border: "1px solid var(--border)", borderRadius: 10 };

export default function AdminOverview() {
  const { data, error } = useApi<Json>("/api/admin/overview");
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;
  const students = data.departments.reduce((s: number, d: Json) => s + d.students, 0);
  const risk = data.risk_by_department.reduce((s: number, d: Json) => s + d.at_risk, 0);
  const funnel = data.placement.overall;
  return (
    <>
      <PageHead title="Institute overview" sub={`Term ${data.term} · live from the database and the champion forecast model`} />
      <div className="grid g4">
        <Link className="card stat pad-s" href="/admin/students"><span className="label">Students</span><div className="value">{students}</div><div className="hint">{data.departments.length} departments · open the directory</div></Link>
        <Link className="card stat pad-s" href="/admin/fees"><span className="label">Fee collection</span><div className="value" style={{ color: data.fees.overdue?.count ? "var(--accent)" : undefined }}>{fmt.pct(data.collection_pct)}</div><div className="hint">{data.fees.overdue?.count ?? 0} overdue invoices</div></Link>
        <Link className="card stat pad-s" href="/admin/students"><span className="label">High-risk enrolments</span><div className="value" style={{ color: risk ? "var(--danger)" : undefined }}>{risk}</div><div className="hint">Course-level forecasts below 40%</div></Link>
        <div className="card stat pad-s"><span className="label">Needs a decision</span><div className="value">{data.pending_verifications + data.pending_waivers + (data.pending_activities ?? 0)}</div>
          <div className="hint"><Link href="/admin/fees">{data.pending_verifications} payments</Link> · <Link href="/admin/fees">{data.pending_waivers} waivers</Link> · <Link href="/admin/activities">{data.pending_activities ?? 0} achievement claims</Link></div></div>
      </div>
      <div className="grid g2">
        <Card title="Academic risk by department">
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={data.risk_by_department} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis dataKey="department" tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <YAxis allowDecimals={false} tick={{ fill: "var(--text-muted)", fontSize: 12 }} stroke="var(--border)" />
                <Tooltip contentStyle={tip} cursor={{ fill: "var(--primary-soft)" }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="at_risk" name="High risk" stackId="a" fill="var(--danger)" />
                <Bar dataKey="watch" name="Watch" stackId="a" fill="var(--warning)" />
                <Bar dataKey="on_track" name="On track" stackId="a" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <p className="sr-only">{data.risk_by_department.map((d: Json) => `${d.department}: ${d.at_risk} high risk, ${d.watch} watch`).join("; ")}</p>
        </Card>
        <Card title="Fees this term">
          <table className="t compact">
            <thead><tr><th>Status</th><th className="num">Invoices</th><th className="num">Billed</th><th className="num">Collected</th><th className="num">Waived</th></tr></thead>
            <tbody>{Object.entries(data.fees).map(([k, v]) => { const x = v as Json; return (
              <tr key={k}><td>{fmt.title(k)}</td><td className="num">{x.count}</td><td className="num">{fmt.inr(x.due)}</td><td className="num">{fmt.inr(x.paid)}</td><td className="num">{fmt.inr(x.waived)}</td></tr>); })}</tbody>
          </table>
          <div className="row" style={{ marginTop: 12 }}><Link className="btn sm" href="/admin/fees">Open fees & waivers</Link></div>
        </Card>
      </div>
      <div className="grid g3">
        <Card title="Placement pipeline" actions={<Link className="btn sm ghost" href="/admin/placements">Funnel</Link>}>
          <ul className="list">{data.placement.stages.map((s: string) => <li key={s} className="row between"><span>{fmt.title(s)}</span><span className="mono">{funnel[s]}</span></li>)}</ul>
        </Card>
        <Card title="Departments">
          <ul className="list">{data.departments.map((d: Json) => <li key={d.code} className="row between"><span>{d.name}</span><span className="mono small">{d.students} students · {d.faculty} faculty</span></li>)}</ul>
        </Card>
        <Card title="AI reliability" actions={<Link className="btn sm ghost" href="/admin/reliability">Details</Link>}>
          <dl className="kv">
            <dt>Configured providers</dt><dd>{data.llm.configured.length ? data.llm.configured.join(", ") : "None (offline fallbacks)"}</dd>
            <dt>Cache hit rate</dt><dd className="mono">{data.llm.cache_hit_rate === null ? "—" : fmt.pct(data.llm.cache_hit_rate * 100)}</dd>
            <dt>Fallback answers</dt><dd className="mono">{data.llm.fallbacks}</dd>
          </dl>
        </Card>
      </div>
    </>
  );
}
