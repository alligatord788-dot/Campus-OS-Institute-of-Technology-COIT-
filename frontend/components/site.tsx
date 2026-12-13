"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useApi } from "@/lib/hooks";
import type { Json } from "@/lib/api";
import { Crest } from "./art";
import { ThemeToggle } from "./shell";

const LINKS = [
  { href: "/admission", label: "Admissions" },
  { href: "/calendar", label: "Academic calendar" },
  { href: "/news", label: "News" },
];

export function useInstitute() {
  return useApi<Json>("/api/public/institute");
}

export function SiteHeader() {
  const path = usePathname();
  const { data } = useInstitute();
  const p = data?.profile;
  return (
    <header className="site-head">
      <Link href="/" className="site-brand">
        <Crest size={40} />
        <span>
          <span className="site-name">{p?.name ?? "Campus OS Institute of Technology"}</span>
          <span className="site-place">{p ? `${p.city} · Established ${p.established}` : " "}</span>
        </span>
      </Link>
      <nav className="site-nav" aria-label="Institute">
        {LINKS.map((l) => <Link key={l.href} href={l.href} aria-current={path.startsWith(l.href) ? "page" : undefined}>{l.label}</Link>)}
      </nav>
      <div className="row" style={{ flexWrap: "nowrap" }}>
        <ThemeToggle />
        {path === "/login" ? null : <Link className="btn primary" href="/login">Sign in to your portal</Link>}
      </div>
    </header>
  );
}

export function SiteFooter() {
  const { data } = useInstitute();
  const p = data?.profile;
  return (
    <footer className="site-foot">
      <div>
        <strong className="serif" style={{ fontSize: 17 }}>{p?.name}</strong>
        <div className="small muted">{p?.city}{p?.accreditation ? ` · ${p.accreditation}` : ""}</div>
      </div>
      <nav className="row small" aria-label="Footer">
        <Link href="/admission">Admissions</Link><Link href="/calendar">Academic calendar</Link><Link href="/news">News</Link><Link href="/login">Portal sign-in</Link>
      </nav>
      <p className="small muted" style={{ flexBasis: "100%" }}>{p?.note} Powered by Campus OS.</p>
    </footer>
  );
}

export function SitePage({ children }: { children: ReactNode }) {
  return (
    <div className="site">
      <SiteHeader />
      <main id="main" className="site-main">{children}</main>
      <SiteFooter />
    </div>
  );
}

const MONTH = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
export function dayLabel(iso: string) {
  const [, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTH[m - 1]}`;
}
export function rangeLabel(start: string, end?: string | null) {
  if (!end || end === start) return dayLabel(start);
  const [y1, m1, d1] = start.split("-").map(Number);
  const [y2, m2, d2] = end.split("-").map(Number);
  if (y1 === y2 && m1 === m2) return `${d1}–${d2} ${MONTH[m1 - 1]}`;
  return `${dayLabel(start)} – ${dayLabel(end)}${y1 !== y2 ? ` ${y2}` : ""}`;
}

export const KIND_LABEL: Record<string, string> = {
  teaching: "Teaching", exam: "Examinations", holiday: "Holiday", registration: "Registration", break: "Break", event: "Event", deadline: "Deadline",
};
