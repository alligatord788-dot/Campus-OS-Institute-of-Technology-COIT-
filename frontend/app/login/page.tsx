"use client";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { BriefcaseBusiness, GraduationCap, ShieldCheck } from "lucide-react";
import { post } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { ThemeToggle } from "@/components/shell";
import { Field } from "@/components/ui";

const ROLES = [
  { role: "faculty", icon: <BriefcaseBusiness size={20} />, title: "Professor", line: "Course-scoped: attendance, marks, relative grading, anonymous feedback, research openings." },
  { role: "student", icon: <GraduationCap size={20} />, title: "Student", line: "Personal hub: forecasts, careers, resume, learning paths, opportunities, fees." },
  { role: "admin", icon: <ShieldCheck size={20} />, title: "Admin / Placement cell", line: "Institute-wide: fees, admissions, corporate drives, MLOps and AI reliability." },
];

function LoginInner() {
  const router = useRouter();
  const params = useSearchParams();
  const next = params.get("next");
  const { data: demo } = useApi<{ accounts: { role: string; name: string }[] }>("/api/auth/demo-accounts");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState("");

  const go = (role: string) => router.push(next && next.startsWith(`/${role}`) ? next : `/${role}`);
  const demoLogin = async (role: string) => {
    setBusy(role); setErr("");
    try { await post(`/api/auth/demo/${role}`); go(role); } catch (e) { setErr((e as Error).message); } finally { setBusy(""); }
  };
  const login = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy("form"); setErr("");
    try { const me = await post<{ role: string }>("/api/auth/login", { email, password }); go(me.role); }
    catch (e2) { setErr((e2 as Error).message); } finally { setBusy(""); }
  };
  const nameFor = (role: string) => demo?.accounts.find((a) => a.role === role)?.name;

  return (
    <div style={{ minHeight: "100vh" }}>
      <div className="row between" style={{ padding: "14px 24px" }}>
        <Link href="/" className="brand" style={{ color: "var(--text)", padding: 0 }}><span className="brand-mark">CO</span><span>Campus OS</span></Link>
        <ThemeToggle />
      </div>
      <div className="content" style={{ maxWidth: 980 }}>
        <div>
          <h1>Sign in</h1>
          <p className="text-2" style={{ marginTop: 4 }}>Each role sees only its own data. The API enforces this independently of the screens.</p>
        </div>
        {demo ? (
          <section className="stack">
            <div className="row between"><h3>Demo role switcher</h3><span className="chip info">Demo mode · synthetic data</span></div>
            <div className="grid g3">
              {ROLES.map((r) => (
                <button key={r.role} className="card role-card" onClick={() => demoLogin(r.role)} disabled={!!busy} type="button">
                  <span className="row" style={{ color: "var(--primary)" }}>{r.icon}<strong style={{ color: "var(--text)" }}>{r.title}</strong></span>
                  <span className="small text-2">{r.line}</span>
                  <span className="small muted">Signs in as <strong>{nameFor(r.role) ?? "…"}</strong>{busy === r.role ? " …" : ""}</span>
                </button>
              ))}
            </div>
          </section>
        ) : null}
        <form className="card stack" onSubmit={login} style={{ maxWidth: 440 }}>
          <h3>Sign in with email</h3>
          <Field label="Email"><input className="input" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required /></Field>
          <Field label="Password"><input className="input" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required /></Field>
          {err ? <p className="err" role="alert">{err}</p> : null}
          <div className="row"><button className="btn primary" disabled={!!busy} type="submit">Sign in</button></div>
        </form>
      </div>
    </div>
  );
}

export default function LoginPage() {
  return <Suspense fallback={null}><LoginInner /></Suspense>;
}
