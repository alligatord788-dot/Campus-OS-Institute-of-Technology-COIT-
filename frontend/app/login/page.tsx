"use client";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, BookOpenCheck, Building2, GraduationCap, Info } from "lucide-react";
import { post } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { SitePage } from "@/components/site";
import { Field } from "@/components/ui";

type Role = "student" | "faculty" | "admin";
const ROLES: { role: Role; icon: React.ReactNode; title: string; who: string; line: string; email: string }[] = [
  { role: "student", icon: <GraduationCap size={26} strokeWidth={1.6} />, title: "Student", who: "Undergraduate and postgraduate students",
    line: "Your courses, marks, attendance, study materials, careers, fees and campus score.", email: "rollno@students.institute.ac.in" },
  { role: "faculty", icon: <BookOpenCheck size={26} strokeWidth={1.6} />, title: "Professor", who: "Faculty and course instructors",
    line: "Attendance, marks, relative grading, study materials, feedback and research openings.", email: "name@institute.ac.in" },
  { role: "admin", icon: <Building2 size={26} strokeWidth={1.6} />, title: "Administration", who: "Registrar, accounts, placement and student affairs",
    line: "Records, fees and waivers, admissions, placements, activities and the institute website.", email: "office@institute.ac.in" },
];

function SignIn() {
  const router = useRouter();
  const params = useSearchParams();
  const pre = params.get("role") as Role | null;
  const next = params.get("next");
  const { data: health } = useApi<{ demo_mode: boolean }>("/api/health");
  const [role, setRole] = useState<Role | null>(pre && ROLES.some((r) => r.role === pre) ? pre : null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => { if (next) { const r = next.split("/")[1] as Role; if (ROLES.some((x) => x.role === r)) setRole(r); } }, [next]);

  const card = ROLES.find((r) => r.role === role);
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!role) return;
    setBusy(true); setErr("");
    try {
      await post(`/api/auth/sign-in/${role}`, { role, email, password });
      router.push(next && next.startsWith(`/${role}`) ? next : `/${role}`);
    } catch (e2) { setErr((e2 as Error).message); setBusy(false); }
  };

  return (
    <SitePage>
      {!card ? (
        <>
          <div className="page-intro">
            <h1>Sign in to your portal</h1>
            <p>Choose who you are. You will sign in with the email and password issued by the institute.</p>
          </div>
          <div className="role-pick">
            {ROLES.map((r) => (
              <button key={r.role} className="role-tile" onClick={() => { setRole(r.role); setErr(""); }} type="button">
                <span className="role-icon">{r.icon}</span>
                <strong className="serif">{r.title}</strong>
                <span className="small muted">{r.who}</span>
                <span className="small text-2">{r.line}</span>
              </button>
            ))}
          </div>
        </>
      ) : (
        <div className="signin-wrap">
          <button className="btn ghost sm" onClick={() => setRole(null)} type="button" style={{ alignSelf: "flex-start" }}><ArrowLeft size={14} />All portals</button>
          {health?.demo_mode ? (
            <div className="demo-note" role="note">
              <Info size={18} aria-hidden style={{ flex: "none", marginTop: 2 }} />
              <div>
                <strong>This is a demonstration deployment.</strong> There are no real accounts here, so you can type <em>any</em> email
                address and <em>any</em> password to open the {card.title.toLowerCase()} portal with sample data.
                When an institute uses Campus OS, everyone signs in with the credentials the institute issues, and each person sees only their own portal.
              </div>
            </div>
          ) : null}
          <form className="signin-card" onSubmit={submit}>
            <div className="row" style={{ gap: 12 }}>
              <span className="role-icon">{card.icon}</span>
              <div><h2 style={{ fontSize: 24 }}>{card.title} sign-in</h2><p className="small muted">{card.who}</p></div>
            </div>
            <Field label="Institute email">
              <input className="input" type="email" autoComplete="username" placeholder={card.email} value={email}
                onChange={(e) => setEmail(e.target.value)} required autoFocus />
            </Field>
            <Field label="Password">
              <input className="input" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
            </Field>
            {err ? <p className="err" role="alert">{err}</p> : null}
            <button className="btn primary lg" disabled={busy} type="submit">{busy ? "Signing in…" : `Sign in as ${card.title.toLowerCase()}`}</button>
            <p className="small muted">Forgot your password? Contact the computer centre helpdesk. <Link href="/">Back to the institute site</Link></p>
          </form>
        </div>
      )}
    </SitePage>
  );
}

export default function LoginPage() {
  return <Suspense fallback={null}><SignIn /></Suspense>;
}
