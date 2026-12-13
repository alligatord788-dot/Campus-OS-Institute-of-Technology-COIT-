"use client";
import Link from "next/link";
import { ArrowRight, CalendarDays, Newspaper } from "lucide-react";
import { CampusArt } from "@/components/art";
import { KIND_LABEL, SitePage, rangeLabel, useInstitute } from "@/components/site";
import { fmt, type Json } from "@/lib/api";

const ROLES = [
  { role: "student", title: "Students", line: "Courses, marks, attendance, study help, careers and fees." },
  { role: "faculty", title: "Professors", line: "Attendance, marks, grading, study materials and research openings." },
  { role: "admin", title: "Administration", line: "Records, fees, admissions, placements and the institute website." },
];

export default function Home() {
  const { data } = useInstitute();
  const p = data?.profile;
  return (
    <SitePage>
      <section className="hero">
        <div className="hero-copy">
          <p className="hero-motto">{p?.motto ?? " "}</p>
          <h1 className="hero-title">{p?.name ?? "Campus OS Institute of Technology"}</h1>
          <p className="hero-lede">{p?.about}</p>
          <div className="row" style={{ gap: 10 }}>
            <Link className="btn primary lg" href="/login">Sign in to your portal</Link>
            <Link className="btn lg" href="/admission">Check your B.Tech admission chances</Link>
          </div>
        </div>
        <CampusArt className="hero-art" />
      </section>

      <section className="front" aria-label="Institute at a glance, news and calendar">
        <article className="front-col">
          <h2>The institute</h2>
          <dl className="ranks">
            {(p?.rankings ?? []).map((r: Json) => (
              <div key={r.name}><dt>{r.name} {r.year}</dt><dd className="serif">{r.rank}</dd></div>
            ))}
          </dl>
          <div className="facts">
            <div><span className="muted small">Established</span><strong>{p?.established}</strong></div>
            {(p?.facts ?? []).map((f: Json) => <div key={f.label}><span className="muted small">{f.label}</span><strong>{f.value}</strong></div>)}
          </div>
          <p className="small muted">{p?.accreditation}</p>
        </article>

        <article className="front-col">
          <h2><Newspaper size={18} aria-hidden /> News</h2>
          <ul className="news-list">
            {(data?.news ?? []).map((n: Json) => (
              <li key={n.id}>
                <div className="small muted">{fmt.date(n.published_on)} · {fmt.title(n.category)}</div>
                <Link href={`/news#n${n.id}`} className="news-title">{n.title}</Link>
                <p className="small text-2">{n.summary}</p>
              </li>
            ))}
          </ul>
          <Link className="more" href="/news">All news <ArrowRight size={14} aria-hidden /></Link>
        </article>

        <article className="front-col">
          <h2><CalendarDays size={18} aria-hidden /> Academic calendar</h2>
          <p className="small text-2">Coming up in the 2026-27 academic year. Holidays and examination dates as notified by the Academic Section.</p>
          <ol className="upcoming">
            {(data?.upcoming ?? []).map((e: Json) => (
              <li key={e.id} data-kind={e.kind}>
                <span className="when">{rangeLabel(e.start, e.end)}</span>
                <span><strong>{e.title}</strong><span className="small muted"> · {KIND_LABEL[e.kind]} · {e.semester}</span></span>
              </li>
            ))}
          </ol>
          <Link className="more" href="/calendar">Full semester schedule <ArrowRight size={14} aria-hidden /></Link>
        </article>
      </section>

      <section className="portals" aria-label="Portals">
        <h2>Members of the institute</h2>
        <p className="text-2">Sign in with the account the institute gave you. Each portal shows only what your role is allowed to see.</p>
        <div className="portal-row">
          {ROLES.map((r) => (
            <Link key={r.role} className="portal" href={`/login?role=${r.role}`}>
              <strong className="serif">{r.title}</strong>
              <span className="small text-2">{r.line}</span>
              <span className="more">Sign in <ArrowRight size={14} aria-hidden /></span>
            </Link>
          ))}
        </div>
      </section>
    </SitePage>
  );
}
