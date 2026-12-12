import Link from "next/link";
import { ShieldCheck, Sparkles, Workflow } from "lucide-react";
import { ThemeToggle } from "@/components/shell";

export default function Landing() {
  return (
    <div>
      <div className="row between" style={{ padding: "14px 24px" }}>
        <span className="brand" style={{ padding: 0 }}><span className="brand-mark">CO</span><span>Campus OS</span></span>
        <div className="row"><Link className="btn ghost" href="/chances">Check your chances</Link><ThemeToggle /><Link className="btn primary" href="/login">Sign in</Link></div>
      </div>
      <section className="landing-hero">
        <span className="chip primary" style={{ alignSelf: "flex-start" }}>Education & career intelligence</span>
        <h1 className="display">One campus platform for students, professors and the admin office.</h1>
        <p className="text-2" style={{ fontSize: 17, lineHeight: "28px", maxWidth: 720 }}>
          Course-wise forecasts with reasons, relative grading in minutes, anonymous feedback with AI summaries,
          career and opportunity matching, simulated fee payments and an admission assistant on official JoSAA and MCC closing ranks.
        </p>
        <div className="row"><Link className="btn primary" href="/login">Open the demo</Link><Link className="btn" href="/chances">JEE / NEET chances</Link></div>
      </section>
      <section className="content" style={{ maxWidth: 1080 }}>
        <div className="grid g3">
          <div className="card stack tight"><ShieldCheck color="var(--primary)" aria-hidden /><h3>Strict data isolation</h3>
            <p className="text-2 small">Professors see only the courses they teach; students see only themselves. Out-of-scope requests return 404, and an automated test suite proves it.</p></div>
          <div className="card stack tight"><Sparkles color="var(--primary)" aria-hidden /><h3>AI that never goes dark</h3>
            <p className="text-2 small">Every AI feature runs through a router across several providers with caching, validation and an offline fallback, so the demo works even with no keys.</p></div>
          <div className="card stack tight"><Workflow color="var(--primary)" aria-hidden /><h3>Explainable predictions</h3>
            <p className="text-2 small">Forecasts show the top factors behind each number, use a frozen evaluation set, champion/challenger promotion and drift checks.</p></div>
        </div>
        <p className="small muted">All people, companies and payments in this demo are synthetic. Closing-rank data comes from official JoSAA and MCC publications.</p>
      </section>
    </div>
  );
}
