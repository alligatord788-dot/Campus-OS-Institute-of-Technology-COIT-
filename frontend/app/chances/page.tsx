"use client";
import Link from "next/link";
import { useState } from "react";
import { api, fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { ThemeToggle } from "@/components/shell";
import { AdmissionResults } from "@/components/admission";
import { Field, Tabs } from "@/components/ui";

export default function Chances() {
  const { data: opts } = useApi<Json>("/api/public/admissions/options");
  const [exam, setExam] = useState<"main" | "advanced" | "neet">("main");
  const [rank, setRank] = useState("15000");
  const [category, setCategory] = useState("OPEN");
  const [gender, setGender] = useState("Gender-Neutral");
  const [branches, setBranches] = useState<string[]>([]);
  const [res, setRes] = useState<Json>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const run = async (e: React.FormEvent) => {
    e.preventDefault(); setBusy(true); setErr("");
    try {
      const q = exam === "neet"
        ? `/api/public/admissions/neet?rank=${rank}&category=${encodeURIComponent(category)}`
        : `/api/public/admissions/jee?rank=${rank}&category=${encodeURIComponent(category)}&gender=${encodeURIComponent(gender)}&exam=${exam}&explain=true&branches=${encodeURIComponent(branches.join(","))}`;
      setRes(await api(q));
    } catch (e2) { setErr((e2 as Error).message); } finally { setBusy(false); }
  };
  const cats: string[] = exam === "neet" ? opts?.neet_categories ?? ["OPEN"] : opts?.jee_categories ?? ["OPEN"];

  return (
    <div>
      <div className="row between" style={{ padding: "14px 24px" }}>
        <Link href="/" className="brand" style={{ color: "var(--text)", padding: 0 }}><span className="brand-mark">CO</span><span>Campus OS</span></Link>
        <div className="row"><ThemeToggle /><Link className="btn" href="/login">Sign in</Link></div>
      </div>
      <main className="content" id="main">
        <div><h1>Check your chances</h1><p className="text-2" style={{ marginTop: 4 }}>Safe, target and reach options from official closing ranks of the last counselling rounds. Guidance only — not a prediction of allotment.</p></div>
        <form className="card stack" onSubmit={run}>
          <Tabs value={exam} onChange={(v) => { setExam(v); setRes(null); setCategory("OPEN"); }} items={[
            { value: "main", label: "JEE Main (NIT, IIIT, GFTI)" }, { value: "advanced", label: "JEE Advanced (IIT)" }, { value: "neet", label: "NEET UG (MCC)" }]} />
          <div className="grid g4">
            <Field label={exam === "neet" ? "NEET all-India rank" : exam === "advanced" ? "JEE Advanced CRL / category rank" : "JEE Main CRL / category rank"}>
              <input className="input mono" inputMode="numeric" value={rank} onChange={(e) => setRank(e.target.value.replace(/\D/g, ""))} required />
            </Field>
            <Field label="Category"><select className="input" value={category} onChange={(e) => setCategory(e.target.value)}>{cats.map((c) => <option key={c}>{c}</option>)}</select></Field>
            {exam !== "neet" ? (
              <Field label="Seat pool"><select className="input" value={gender} onChange={(e) => setGender(e.target.value)}>
                <option value="Gender-Neutral">Gender-neutral</option><option value="Female-only (including Supernumerary)">Female (includes gender-neutral)</option></select></Field>
            ) : null}
            <div className="field" style={{ justifyContent: "flex-end" }}><button className="btn primary" disabled={busy || !rank} type="submit">{busy ? "Checking…" : "Show options"}</button></div>
          </div>
          {exam !== "neet" ? (
            <div className="row">{(opts?.branches ?? []).map((b: string) => (
              <button type="button" key={b} className={`chip ${branches.includes(b) ? "primary" : "outline"}`} style={{ cursor: "pointer" }}
                onClick={() => setBranches((x) => x.includes(b) ? x.filter((y) => y !== b) : [...x, b])} aria-pressed={branches.includes(b)}>{b}</button>))}
              <span className="small muted">Optional branch filter</span></div>
          ) : null}
          {err ? <p className="err">{err}</p> : null}
        </form>
        {res ? <AdmissionResults res={res} neet={exam === "neet"} /> : null}
        <p className="small muted">Ranks entered: {fmt.num(Number(rank))}. Data: JoSAA 2024–2026 final rounds; MCC 2024–2025 rounds 1 and 3.</p>
      </main>
    </div>
  );
}
