"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  BarChart3, Bot, BookOpen, Briefcase, CalendarCheck, ClipboardList, Cpu, FileText, Flame, GraduationCap, Home, IndianRupee, Landmark,
  LayoutDashboard, LogOut, Search, Medal, Globe, MessageSquare, Mic, Moon, Route, ScrollText, Send, ShieldCheck, Sun, Trophy, User, Users, X, FlaskConical, Activity,
} from "lucide-react";
import { api, post, type Json } from "@/lib/api";
import { MeProvider, PageProvider, useApi, useMe, usePageContext } from "@/lib/hooks";
import { AiMeta, RankPill } from "./ui";
import { Crest } from "./art";

type NavItem = { href: string; label: string; icon: ReactNode };
const S = 18;
const NAV: Record<string, { group?: string; items: NavItem[] }[]> = {
  student: [
    { items: [
      { href: "/student", label: "Home", icon: <Home size={S} /> },
      { href: "/student/academics", label: "Academics", icon: <GraduationCap size={S} /> },
      { href: "/student/profile", label: "Profile", icon: <User size={S} /> },
    ] },
    { group: "Career", items: [
      { href: "/student/opportunities", label: "Opportunities", icon: <Briefcase size={S} /> },
      { href: "/student/applications", label: "My applications", icon: <ClipboardList size={S} /> },
      { href: "/student/careers", label: "Careers", icon: <Route size={S} /> },
      { href: "/student/resume", label: "Resume & ATS", icon: <FileText size={S} /> },
      { href: "/student/learning", label: "Learning paths", icon: <BookOpen size={S} /> },
      { href: "/student/interview", label: "Interview prep", icon: <Mic size={S} /> },
    ] },
    { group: "Campus", items: [
      { href: "/student/fees", label: "Fees", icon: <IndianRupee size={S} /> },
      { href: "/student/feedback", label: "Course feedback", icon: <MessageSquare size={S} /> },
      { href: "/student/leaderboard", label: "Progress", icon: <Trophy size={S} /> },
    ] },
  ],
  faculty: [
    { items: [
      { href: "/faculty", label: "My courses", icon: <LayoutDashboard size={S} /> },
      { href: "/faculty/research", label: "Research openings", icon: <FlaskConical size={S} /> },
    ] },
  ],
  admin: [
    { items: [
      { href: "/admin", label: "Overview", icon: <LayoutDashboard size={S} /> },
      { href: "/admin/students", label: "Students", icon: <Users size={S} /> },
      { href: "/admin/faculty", label: "Faculty & courses", icon: <CalendarCheck size={S} /> },
      { href: "/admin/fees", label: "Fees & waivers", icon: <IndianRupee size={S} /> },
    ] },
    { group: "Intelligence", items: [
      { href: "/admin/admissions", label: "Admissions", icon: <Landmark size={S} /> },
      { href: "/admin/opportunities", label: "Corporate drives", icon: <Briefcase size={S} /> },
      { href: "/admin/placements", label: "Placement funnel", icon: <BarChart3 size={S} /> },
    ] },
    { group: "Campus life", items: [
      { href: "/admin/activities", label: "Activities & awards", icon: <Medal size={S} /> },
      { href: "/admin/site", label: "Institute website", icon: <Globe size={S} /> },
    ] },
    { group: "Governance", items: [
      { href: "/admin/mlops", label: "MLOps", icon: <Cpu size={S} /> },
      { href: "/admin/reliability", label: "AI reliability", icon: <Activity size={S} /> },
      { href: "/admin/audit", label: "Audit log", icon: <ScrollText size={S} /> },
    ] },
  ],
};

export function useTheme() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  useEffect(() => {
    setTheme((document.documentElement.dataset.theme as "light" | "dark") || "light");
  }, []);
  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("cos-theme", next); } catch { /* storage unavailable */ }
    setTheme(next);
  };
  return { theme, toggle };
}

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  return (
    <button className="btn ghost icon-btn" onClick={toggle} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`} type="button">
      {theme === "dark" ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}

function isActive(pathname: string, href: string) {
  const root = href.split("/").length === 2;
  return root ? pathname === href : pathname === href || pathname.startsWith(href + "/");
}

function StudentPills() {
  const { data } = useApi<Json>("/api/student/home");
  if (!data) return null;
  const g = data.gamification;
  return (
    <div className="row">
      <span className="pill" title="Daily streak"><Flame size={15} color="var(--accent)" aria-hidden /><span className="mono">{g.streak.current}</span><span className="sr-only">day streak</span></span>
      <RankPill rating={g.campus.score} rank={g.campus.rank.name} tier={g.campus.rank.tier} href="/student/leaderboard" />
    </div>
  );
}

/* Jump to any course by its code, e.g. CHL501. Registered or not, the course page explains what you can do. */
function CourseFinder() {
  const router = useRouter();
  const [code, setCode] = useState("");
  const [bad, setBad] = useState(false);
  const go = (e: React.FormEvent) => {
    e.preventDefault();
    const c = code.trim().toUpperCase().replace(/\s+/g, "");
    if (!/^[A-Z]{3}\d{3}$/.test(c)) { setBad(true); return; }
    setBad(false); setCode(""); router.push(`/student/courses/${c}`);
  };
  return (
    <form className="finder" onSubmit={go} role="search">
      <Search size={15} aria-hidden />
      <input value={code} onChange={(e) => { setCode(e.target.value); setBad(false); }} placeholder="Open a course: CHL501, COL301…"
        aria-label="Open a course by its code" aria-invalid={bad} maxLength={8} />
      {bad ? <span className="finder-hint" role="alert">Use 3 letters and 3 digits, like CHL502</span> : null}
    </form>
  );
}

export function AppShell({ role, children }: { role: "student" | "faculty" | "admin"; children: ReactNode }) {
  return (
    <MeProvider>
      <PageProvider>
        <ShellInner role={role}>{children}</ShellInner>
      </PageProvider>
    </MeProvider>
  );
}

function ShellInner({ role, children }: { role: "student" | "faculty" | "admin"; children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { me } = useMe();
  const [open, setOpen] = useState(false);
  const groups = NAV[role];
  const items = groups.flatMap((g) => g.items);
  const alias: Record<string, string> = { "/student/courses": "/student/academics", "/student/assessments": "/student/academics", "/faculty/courses": "/faculty" };
  const key = Object.keys(alias).find((k) => pathname.startsWith(k + "/"));
  const current = key ? items.find((i) => i.href === alias[key])
    : items.filter((i) => isActive(pathname, i.href)).sort((a, b) => b.href.length - a.href.length)[0]
      ?? items.filter((i) => i.href.split("/").length > 2 && pathname.startsWith(i.href + "/"))[0];

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setOpen((o) => !o); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const signOut = async () => {
    await post("/api/auth/logout").catch(() => null);
    router.push("/login");
  };

  return (
    <div className="shell">
      <aside className="rail" aria-label="Main navigation">
        <Link href={`/${role}`} className="brand">
          <Crest /><span><span className="brand-name">Campus OS</span><span className="brand-sub">Institute of Technology</span></span>
        </Link>
        {groups.map((g, i) => (
          <div key={i}>
            {g.group ? <div className="nav-group label">{g.group}</div> : null}
            <nav className="nav">
              {g.items.map((it) => (
                <Link key={it.href} href={it.href} aria-current={current?.href === it.href ? "page" : undefined}>{it.icon}<span>{it.label}</span></Link>
              ))}
            </nav>
          </div>
        ))}
        <div className="rail-foot stack tight">
          <div className="small" style={{ fontWeight: 600 }}>{me?.name ?? "…"}</div>
          <div className="small muted">
            {role === "student" ? `${me?.roll_no ?? ""} · ${me?.department_code ?? ""}` : role === "faculty" ? me?.designation : me?.title}
          </div>
          <div className="row" style={{ marginTop: 6 }}>
            {me?.demo_mode ? <Link className="btn sm" href="/login?switch=1"><ShieldCheck size={14} />Switch portal</Link> : null}
            <Link className="btn sm ghost" href="/" title="The institute's public site: admissions, calendar and news">Institute site</Link>
            <button className="btn sm ghost" onClick={signOut} type="button"><LogOut size={14} />Sign out</button>
          </div>
        </div>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="title">{current?.label ?? ""}</div>
          <span className="chip primary" title="Your role">{role === "faculty" ? "Professor" : role === "admin" ? "Admin" : "Student"}</span>
          {role === "student" ? <CourseFinder /> : null}
          {role === "student" ? <StudentPills /> : null}
          <ThemeToggle />
        </header>
        <main className="content" id="main">{children}</main>
      </div>
      <button className="btn primary fab" onClick={() => setOpen(true)} aria-label="Open Copilot (Ctrl+K)" type="button"><Bot size={18} />Copilot</button>
      <Copilot open={open} onClose={() => setOpen(false)} role={role} pageLabel={current?.label ?? ""} />
    </div>
  );
}

const QUICK: Record<string, string[]> = {
  student: ["How am I doing in my courses?", "Which opportunities fit me?", "What is due on my fees?"],
  faculty: ["Which students are at risk?", "Summarise my courses"],
  admin: ["How are fee collections?", "What needs my attention today?"],
};

type Msg = { role: "user" | "bot"; text: string; ai?: Json; action?: Json };

function Copilot({ open, onClose, role, pageLabel }: { open: boolean; onClose: () => void; role: string; pageLabel: string }) {
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const { page } = usePageContext();
  const router = useRouter();
  const end = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLInputElement>(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [msgs]);
  useEffect(() => { if (open) setTimeout(() => input.current?.focus(), 50); }, [open]);

  const send = async (message: string) => {
    if (!message.trim() || busy) return;
    const history = msgs.slice(-6).map((m) => ({ role: m.role === "user" ? "user" : "assistant", text: m.text }));
    setMsgs((m) => [...m, { role: "user", text: message }]);
    setText("");
    setBusy(true);
    try {
      const r = await api<Json>("/api/copilot/chat", { method: "POST", json: { message, page: { label: pageLabel, ...page }, history } });
      setMsgs((m) => [...m, { role: "bot", text: r.reply, ai: r.ai, action: r.action }]);
    } catch (e) {
      setMsgs((m) => [...m, { role: "bot", text: (e as Error).message || "Couldn't reach the Copilot right now." }]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <aside className={`copilot ${open ? "open" : ""}`} aria-hidden={!open} aria-label="Copilot">
      <header>
        <Bot size={18} aria-hidden />
        <strong>Copilot</strong>
        {pageLabel ? <span className="chip outline">Viewing: {pageLabel}</span> : null}
        <span className="spacer" />
        <button className="btn ghost icon-btn" onClick={onClose} aria-label="Close Copilot" type="button" tabIndex={open ? 0 : -1}><X size={18} /></button>
      </header>
      <div className="msgs">
        {msgs.length === 0 ? (
          <div className="stack">
            <p className="muted small">Ask about anything on your {role === "faculty" ? "courses" : role === "admin" ? "institute dashboard" : "Campus OS hub"}. Answers only use data you are allowed to see.</p>
            <div className="row">{QUICK[role].map((q) => <button key={q} className="chip outline" style={{ cursor: "pointer" }} onClick={() => send(q)} type="button" tabIndex={open ? 0 : -1}>{q}</button>)}</div>
          </div>
        ) : null}
        {msgs.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            {m.text}
            {m.role === "bot" && (m.ai || m.action) ? (
              <div className="row" style={{ marginTop: 8 }}>
                <AiMeta ai={m.ai} />
                {m.action?.type === "open_page" ? (
                  <button className="btn sm" onClick={() => { router.push(m.action.args.path); onClose(); }} type="button">Open page</button>
                ) : null}
              </div>
            ) : null}
          </div>
        ))}
        {busy ? <div className="msg bot muted">Thinking…</div> : null}
        <div ref={end} />
      </div>
      <form onSubmit={(e) => { e.preventDefault(); send(text); }}>
        <input ref={input} className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder="Ask the Copilot…" aria-label="Message" maxLength={1000} tabIndex={open ? 0 : -1} />
        <button className="btn primary icon-btn" aria-label="Send" disabled={busy} type="submit" tabIndex={open ? 0 : -1}><Send size={16} /></button>
      </form>
    </aside>
  );
}
