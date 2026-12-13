"use client";
import { useEffect, useState } from "react";
import { ExternalLink, Plus, Trash2 } from "lucide-react";
import { del, fmt, post, put, type Json } from "@/lib/api";
import { useApi, useAsync } from "@/lib/hooks";
import { Card, ErrorState, Field, Loading, Modal, PageHead, StatusChip, Tabs } from "@/components/ui";
import { KIND_LABEL, rangeLabel } from "@/components/site";

const NEWS_BLANK = { title: "", summary: "", body: "", category: "academics", published_on: "2026-12-12", pinned: false, status: "published" };
const EVENT_BLANK = { academic_year: "2026-27", semester: "Semester II", kind: "holiday", title: "", start: "", end: "" };

export default function Site() {
  const { data, error, reload } = useApi<Json>("/api/admin/site");
  const { busy, run } = useAsync();
  const [tab, setTab] = useState<"profile" | "news" | "calendar">("news");
  const [p, setP] = useState<Json>(null);
  const [news, setNews] = useState<Json>(null);
  const [ev, setEv] = useState<Json>(null);
  useEffect(() => { if (data && !p) setP(data.profile); }, [data, p]);
  if (error) return <ErrorState error={error} />;
  if (!data || !p) return <Loading />;

  const saveProfile = async () => { if (await run(() => put("/api/admin/site/profile", { profile: p }), "Saved. The public site shows the new details now.")) reload(); };
  const saveNews = async () => {
    const r = await run(() => (news.id ? put(`/api/admin/site/news/${news.id}`, news) : post("/api/admin/site/news", news)), news.id ? "News updated" : "News published");
    if (r) { setNews(null); reload(); }
  };
  const delNews = async (n: Json) => { if (window.confirm(`Delete “${n.title}”?`) && await run(() => del(`/api/admin/site/news/${n.id}`), "Deleted")) reload(); };
  const saveEvent = async () => { if (await run(() => post("/api/admin/site/calendar", { ...ev, end: ev.end || null }), "Added to the calendar")) { setEv(null); reload(); } };
  const delEvent = async (e: Json) => { if (window.confirm(`Remove “${e.title}” from the calendar?`) && await run(() => del(`/api/admin/site/calendar/${e.id}`), "Removed")) reload(); };

  return (
    <>
      <PageHead title="Institute website" sub="What visitors see on the public site: institute details and rankings, news and the academic calendar."
        actions={<a className="btn" href="/" target="_blank" rel="noopener noreferrer"><ExternalLink size={15} />View the public site</a>} />
      <Tabs value={tab} onChange={setTab} items={[{ value: "news", label: `News (${data.news.length})` }, { value: "calendar", label: `Academic calendar (${data.calendar.length})` }, { value: "profile", label: "Institute details" }]} />

      {tab === "news" ? (
        <Card className="flush" title="News and announcements" actions={<button className="btn sm primary" onClick={() => setNews({ ...NEWS_BLANK })} type="button"><Plus size={14} />Write news</button>}>
          <table className="t">
            <thead><tr><th>Title</th><th>Category</th><th>Date</th><th>Status</th><th /></tr></thead>
            <tbody>{data.news.map((n: Json) => (
              <tr key={n.id}><td><strong>{n.title}</strong>{n.pinned ? <span className="chip accent" style={{ marginLeft: 8 }}>Pinned</span> : null}<div className="small muted">{n.summary}</div></td>
                <td className="small">{fmt.title(n.category)}</td><td className="small">{fmt.date(n.published_on)}</td><td><StatusChip status={n.status} /></td>
                <td><div className="row" style={{ flexWrap: "nowrap" }}><button className="btn sm" onClick={() => setNews({ ...n })} type="button">Edit</button>
                  <button className="btn sm ghost icon-btn danger" onClick={() => delNews(n)} aria-label={`Delete ${n.title}`} type="button"><Trash2 size={14} /></button></div></td></tr>))}</tbody>
          </table>
        </Card>
      ) : null}

      {tab === "calendar" ? (
        <Card className="flush" title="Academic calendar" actions={<button className="btn sm primary" onClick={() => setEv({ ...EVENT_BLANK })} type="button"><Plus size={14} />Add a date</button>}>
          <table className="t compact">
            <thead><tr><th>When</th><th>What</th><th>Type</th><th>Semester</th><th /></tr></thead>
            <tbody>{data.calendar.map((e: Json) => (
              <tr key={e.id}><td className="small" style={{ whiteSpace: "nowrap" }}>{rangeLabel(e.start, e.end)} {e.start.slice(0, 4)}</td><td>{e.title}</td>
                <td className="small">{KIND_LABEL[e.kind]}</td><td className="small">{e.semester}, {e.academic_year}</td>
                <td><button className="btn sm ghost icon-btn danger" onClick={() => delEvent(e)} aria-label={`Remove ${e.title}`} type="button"><Trash2 size={14} /></button></td></tr>))}</tbody>
          </table>
        </Card>
      ) : null}

      {tab === "profile" ? (
        <div className="grid g2" style={{ alignItems: "start" }}>
          <Card title="Institute details">
            <div className="stack">
              <Field label="Name"><input className="input" value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} /></Field>
              <div className="grid g2">
                <Field label="Motto"><input className="input" value={p.motto} onChange={(e) => setP({ ...p, motto: e.target.value })} /></Field>
                <Field label="City"><input className="input" value={p.city} onChange={(e) => setP({ ...p, city: e.target.value })} /></Field>
                <Field label="Established"><input className="input" inputMode="numeric" value={p.established} onChange={(e) => setP({ ...p, established: Number(e.target.value.replace(/\D/g, "")) || "" })} /></Field>
                <Field label="Accreditation"><input className="input" value={p.accreditation} onChange={(e) => setP({ ...p, accreditation: e.target.value })} /></Field>
              </div>
              <Field label="About"><textarea className="input" rows={4} value={p.about} onChange={(e) => setP({ ...p, about: e.target.value })} /></Field>
              <Field label="Note shown in the site footer"><input className="input" value={p.note} onChange={(e) => setP({ ...p, note: e.target.value })} /></Field>
            </div>
          </Card>
          <div className="stack">
            <Card title="Rankings">
              <div className="stack tight">
                {p.rankings.map((r: Json, i: number) => (
                  <div key={i} className="row" style={{ flexWrap: "nowrap" }}>
                    <input className="input" value={r.name} aria-label="Ranking name" onChange={(e) => setP({ ...p, rankings: p.rankings.map((x: Json, j: number) => (j === i ? { ...x, name: e.target.value } : x)) })} />
                    <input className="input" style={{ width: 80 }} value={r.year} aria-label="Year" onChange={(e) => setP({ ...p, rankings: p.rankings.map((x: Json, j: number) => (j === i ? { ...x, year: Number(e.target.value) || "" } : x)) })} />
                    <input className="input" style={{ width: 80 }} value={r.rank} aria-label="Rank" onChange={(e) => setP({ ...p, rankings: p.rankings.map((x: Json, j: number) => (j === i ? { ...x, rank: e.target.value } : x)) })} />
                  </div>))}
              </div>
            </Card>
            <Card title="Key facts">
              <div className="grid g2">{p.facts.map((f: Json, i: number) => (
                <Field key={i} label={f.label}><input className="input" value={f.value} onChange={(e) => setP({ ...p, facts: p.facts.map((x: Json, j: number) => (j === i ? { ...x, value: e.target.value } : x)) })} /></Field>))}</div>
            </Card>
            <div className="row"><button className="btn primary" disabled={busy} onClick={saveProfile} type="button">Save institute details</button></div>
          </div>
        </div>
      ) : null}

      {news ? (
        <Modal title={news.id ? "Edit news" : "Write news"} onClose={() => setNews(null)}>
          <Field label="Headline"><input className="input" value={news.title} onChange={(e) => setNews({ ...news, title: e.target.value })} maxLength={160} /></Field>
          <Field label="Summary" hint="One or two sentences shown on the home page"><textarea className="input" rows={2} value={news.summary} onChange={(e) => setNews({ ...news, summary: e.target.value })} maxLength={400} /></Field>
          <Field label="Full text (optional)"><textarea className="input" rows={5} value={news.body} onChange={(e) => setNews({ ...news, body: e.target.value })} /></Field>
          <div className="grid g2">
            <Field label="Category"><select className="input" value={news.category} onChange={(e) => setNews({ ...news, category: e.target.value })}>
              {["academics", "research", "placements", "sports", "culture", "campus"].map((c) => <option key={c} value={c}>{fmt.title(c)}</option>)}</select></Field>
            <Field label="Date"><input className="input" type="date" value={news.published_on} onChange={(e) => setNews({ ...news, published_on: e.target.value })} /></Field>
          </div>
          <div className="row">
            <label className="row small"><input type="checkbox" checked={news.pinned} onChange={(e) => setNews({ ...news, pinned: e.target.checked })} />Pin to the top</label>
            <label className="row small"><input type="checkbox" checked={news.status === "draft"} onChange={(e) => setNews({ ...news, status: e.target.checked ? "draft" : "published" })} />Save as draft (not public)</label>
          </div>
          <div className="row"><button className="btn primary" disabled={busy || news.title.length < 5 || news.summary.length < 10} onClick={saveNews} type="button">{news.status === "draft" ? "Save draft" : news.id ? "Save changes" : "Publish"}</button></div>
        </Modal>
      ) : null}
      {ev ? (
        <Modal title="Add a calendar date" onClose={() => setEv(null)}>
          <Field label="What"><input className="input" value={ev.title} onChange={(e) => setEv({ ...ev, title: e.target.value })} placeholder="e.g. Maha Shivaratri" /></Field>
          <div className="grid g2">
            <Field label="Type"><select className="input" value={ev.kind} onChange={(e) => setEv({ ...ev, kind: e.target.value })}>
              {Object.entries(KIND_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Field>
            <Field label="Semester"><select className="input" value={ev.semester} onChange={(e) => setEv({ ...ev, semester: e.target.value })}>
              <option>Semester I</option><option>Semester II</option><option>Summer</option></select></Field>
            <Field label="Academic year"><input className="input" value={ev.academic_year} onChange={(e) => setEv({ ...ev, academic_year: e.target.value })} /></Field>
            <div />
            <Field label="From"><input className="input" type="date" value={ev.start} onChange={(e) => setEv({ ...ev, start: e.target.value })} /></Field>
            <Field label="To (optional)"><input className="input" type="date" value={ev.end} onChange={(e) => setEv({ ...ev, end: e.target.value })} /></Field>
          </div>
          <div className="row"><button className="btn primary" disabled={busy || ev.title.length < 3 || !ev.start} onClick={saveEvent} type="button">Add to calendar</button></div>
        </Modal>
      ) : null}
    </>
  );
}
