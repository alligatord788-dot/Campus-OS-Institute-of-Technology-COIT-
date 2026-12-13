"use client";
import Link from "next/link";
import { Suspense, use, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, BookOpen, CalendarCheck, FileText, GraduationCap, Lock, MessageCircleQuestion, NotebookPen, Sparkles } from "lucide-react";
import { api, fmt, post, type Json } from "@/lib/api";
import { useApi, useAsync, useToast } from "@/lib/hooks";
import { ForecastBlock } from "@/components/forecast";
import { Markdown } from "@/components/md";
import { StudyChat } from "@/components/study";
import { Card, ErrorState, Loading, Meter, Notice, Tabs } from "@/components/ui";

const KIND: Record<string, string> = { lecture: "Lecture notes", tutorial: "Tutorials", practice: "Practice questions", pyq: "Previous-year papers", reference: "Course outline", lab: "Lab manuals" };
const KIND_ORDER = ["lecture", "tutorial", "practice", "pyq", "lab", "reference"];

function Catalog({ c }: { c: Json }) {
  return (
    <div className="grid g3">
      <Card title="About the course" className="span2">
        <p className="text-2" style={{ marginBottom: 12 }}>{c.description}</p>
        <h4 style={{ marginBottom: 6 }}>Topics</h4>
        <div className="row">{c.topics.map((t: string) => <span key={t} className="chip outline">{t}</span>)}</div>
        <h4 style={{ margin: "14px 0 6px" }}>Skills you build</h4>
        <div className="row">{c.skills.map((t: string) => <span key={t} className="chip primary">{t}</span>)}</div>
      </Card>
      <Card title="Course details">
        <dl className="kv">
          <dt>Department</dt><dd>{c.department}</dd>
          <dt>Offered to</dt><dd>{c.offered_to}</dd>
          <dt>Credits</dt><dd>{c.credits}</dd>
          <dt>L-T-P</dt><dd>{c.ltp}</dd>
          <dt>Category</dt><dd>{c.category}</dd>
          <dt>Prerequisites</dt>
          <dd>{c.prerequisites.length ? c.prerequisites.map((p: Json, i: number) => <span key={p.code}>{i ? ", " : ""}<Link href={`/student/courses/${p.code}`}>{p.code}</Link> {p.title}</span>) : "None"}</dd>
          {c.this_term ? (<>
            <dt>This term</dt><dd>{c.this_term.term}, section {c.this_term.section} · {c.this_term.enrolled} students</dd>
            <dt>Instructor</dt><dd>{c.this_term.instructors.map((f: Json) => `${f.name} (${f.designation})`).join(", ") || "To be announced"}</dd>
          </>) : <><dt>This term</dt><dd>Not offered. Usually runs in the {c.usually_offered.toLowerCase()}.</dd></>}
        </dl>
      </Card>
    </div>
  );
}

function Materials({ items, onOpen, active }: { items: Json[]; onOpen: (id: number) => void; active?: number | null }) {
  const groups = KIND_ORDER.map((k) => ({ k, rows: items.filter((m) => m.kind === k) })).filter((g) => g.rows.length);
  if (!items.length) return <p className="muted small">Your instructor hasn&apos;t uploaded materials yet.</p>;
  return (
    <div className="stack" style={{ gap: 18 }}>
      {groups.map((g) => (
        <section key={g.k}>
          <h4 style={{ marginBottom: 4 }}>{KIND[g.k]}</h4>
          <ul className="mat-list">
            {g.rows.map((m) => (
              <li key={m.id}>
                <button className={`mat ${active === m.id ? "on" : ""}`} onClick={() => onOpen(m.id)} type="button">
                  <FileText size={16} aria-hidden style={{ flex: "none", marginTop: 3 }} />
                  <span style={{ minWidth: 0 }}>
                    <strong>{m.title}</strong>
                    <span className="small muted" style={{ display: "block" }}>{m.week ? `Week ${m.week} · ` : ""}{m.description || `${m.words} words`}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

function Reader({ code, id, onBack }: { code: string; id: number; onBack: () => void }) {
  const { data, error } = useApi<Json>(`/api/student/courses/${code}/materials/${id}`);
  return (
    <div className="reader stack">
      <button className="btn ghost sm" onClick={onBack} type="button" style={{ alignSelf: "flex-start" }}><ArrowLeft size={14} />All materials</button>
      {error ? <ErrorState error={error} /> : !data ? <Loading /> : (
        <article className="card" style={{ padding: "28px 32px" }}>
          <p className="small muted">{KIND[data.kind]}{data.week ? ` · Week ${data.week}` : ""} · {data.filename}</p>
          <Markdown text={data.text} />
        </article>
      )}
    </div>
  );
}

function CheckIn({ code }: { code: string }) {
  const [c, setC] = useState("");
  const { busy, run } = useAsync();
  const toast = useToast();
  const go = async (e: React.FormEvent) => {
    e.preventDefault();
    const r = await run(() => post<Json>("/api/student/attendance/checkin", { code: c }));
    if (r) { setC(""); toast(r.already ? `You're already marked present in ${r.course}` : `Marked present in ${r.course}`); }
  };
  return (
    <form className="row" onSubmit={go}>
      <input className="input" inputMode="numeric" maxLength={6} placeholder="6-digit code on the projector" value={c}
        onChange={(e) => setC(e.target.value.replace(/\D/g, ""))} aria-label={`Attendance code for ${code}`} style={{ width: 230 }} />
      <button className="btn" disabled={busy || c.length !== 6} type="submit">Mark me present</button>
    </form>
  );
}

function CoursePage({ code }: { code: string }) {
  const router = useRouter();
  const params = useSearchParams();
  const study = params.get("study") === "1";
  const ask = params.get("ask");
  const { data, error } = useApi<Json>(`/api/student/courses/${code}`);
  const [tab, setTab] = useState<"overview" | "materials" | "marks" | "attendance" | "about">("overview");
  const [reading, setReading] = useState<number | null>(null);
  useEffect(() => {
    const h = typeof window !== "undefined" ? window.location.hash.slice(1) : "";
    if (["materials", "marks", "attendance", "about"].includes(h)) setTab(h as typeof tab);
  }, []);
  if (error) return <ErrorState error={error} />;
  if (!data) return <Loading rows={4} />;
  const c = data.catalog;
  const setStudy = (on: boolean) => router.replace(`/student/courses/${code}${on ? "?study=1" : ""}`, { scroll: false });

  if (!data.registered) {
    return (
      <>
        <div className="course-head">
          <div>
            <p className="small muted">{c.department} · Semester {c.semester_level}</p>
            <h1>{c.code} · {c.title}</h1>
          </div>
          <span className="chip outline"><Lock size={13} aria-hidden />Not registered</span>
        </div>
        <Notice tone="warn">
          <strong>You haven&apos;t registered for {c.code}.</strong> Lecture notes, marks, attendance and the study chat open once you are registered.
          Courses are added during pre-registration (see the <Link href="/calendar">academic calendar</Link>), with your faculty adviser&apos;s approval
          {c.prerequisites.length ? " and after you have passed the prerequisites listed below" : ""}.
        </Notice>
        <Catalog c={c} />
      </>
    );
  }

  const o = data.offering;
  const starters = [`Explain ${c.topics[0]?.toLowerCase() ?? "the first topic"} with an example`, "Give me one exam-style question to practise",
    `What are the most common mistakes in ${c.title}?`];

  if (study) {
    return (
      <div className="study-layout">
        <div className="study-left">
          <div className="row between">
            <div><p className="small muted">Study mode</p><h2>{c.code} · {c.title}</h2></div>
            <button className="btn sm" onClick={() => setStudy(false)} type="button"><ArrowLeft size={14} />Back to course</button>
          </div>
          {reading ? <Reader code={code} id={reading} onBack={() => setReading(null)} /> : <Materials items={data.materials} onOpen={setReading} />}
        </div>
        <StudyChat scope="course" refId={c.code} title={c.code} starters={starters} onOpenMaterial={setReading} onClose={() => setStudy(false)} initialAsk={ask} />
      </div>
    );
  }

  const att = data.attendance;
  return (
    <>
      <div className="course-head">
        <div>
          <p className="small muted">{o.term} · Section {o.section} · {o.instructors.map((f: Json) => f.name).join(", ")}</p>
          <h1>{c.code} · {c.title}</h1>
        </div>
        <button className="btn primary lg" onClick={() => setStudy(true)} type="button"><Sparkles size={16} />Study this course</button>
      </div>
      {data.live_attendance ? <Notice tone="ok"><strong>Attendance is open for this class.</strong> Enter the code on the projector in the Attendance tab.</Notice> : null}

      <div className="grid g4">
        <button className="card stat pad-s" onClick={() => setTab("attendance")} type="button">
          <span className="label">Attendance</span>
          <div className="value" style={{ color: att.pct < 75 ? "var(--danger)" : undefined }}>{fmt.pct(att.pct)}</div>
          <div className="hint">{att.present}/{att.total} classes · class average {fmt.pct(att.class_avg)}</div>
        </button>
        <button className="card stat pad-s" onClick={() => setTab("marks")} type="button">
          <span className="label">Marks so far</span>
          <div className="value">{fmt.pct(data.total_so_far)}</div>
          <div className="hint">{data.assessments.filter((a: Json) => a.held_on).length} of {data.assessments.length} assessments held</div>
        </button>
        <div className="card stat pad-s">
          <span className="label">{data.grade ? "Final grade" : "Forecast"}</span>
          <div className="value">{data.grade ? data.grade.label : fmt.pct(data.forecast?.predicted_pct)}</div>
          <div className="hint">{data.grade ? `${data.grade.total_pct.toFixed(1)}% · grade point ${data.grade.point}` : "predicted final score"}</div>
        </div>
        <button className="card stat pad-s" onClick={() => setTab("materials")} type="button">
          <span className="label">Study materials</span>
          <div className="value">{data.materials.length}</div>
          <div className="hint">notes, tutorials and past papers</div>
        </button>
      </div>

      <Tabs value={tab} onChange={setTab} items={[
        { value: "overview", label: "Overview" }, { value: "materials", label: "Materials" }, { value: "marks", label: "Marks" },
        { value: "attendance", label: "Attendance" }, { value: "about", label: "About the course" }]} />

      {tab === "overview" ? (
        <div className="grid g2">
          <Card title={data.grade ? "Your result" : "Where you stand"}>
            {data.grade ? <p>Published grade <strong>{data.grade.label}</strong> with {data.grade.total_pct.toFixed(1)}% overall.</p> : <ForecastBlock f={data.forecast} />}
          </Card>
          <div className="stack">
            <Card title="Start reading">
              <ul className="list">
                {data.materials.slice(0, 4).map((m: Json) => (
                  <li key={m.id} className="row between">
                    <button className="linkish" onClick={() => { setTab("materials"); setReading(m.id); }} type="button"><BookOpen size={14} aria-hidden /> {m.title}</button>
                    <span className="small muted">{KIND[m.kind]}</span>
                  </li>))}
              </ul>
            </Card>
            <Card title="Get help">
              <div className="stack tight">
                <button className="linkish" onClick={() => setStudy(true)} type="button"><MessageCircleQuestion size={15} aria-hidden /> Ask the course tutor a question</button>
                <Link href="/student/learning"><NotebookPen size={15} aria-hidden /> Make a revision plan for {c.code}</Link>
                <Link href="/student/academics"><GraduationCap size={15} aria-hidden /> See all your courses and grades</Link>
              </div>
            </Card>
          </div>
        </div>
      ) : null}

      {tab === "materials" ? (
        reading ? <Reader code={code} id={reading} onBack={() => setReading(null)} /> : <Card><Materials items={data.materials} onOpen={setReading} /></Card>
      ) : null}

      {tab === "marks" ? (
        <Card className="flush" title="Assessments">
          <table className="t">
            <thead><tr><th>Assessment</th><th>Held on</th><th className="num">Weight</th><th className="num">Your marks</th><th className="num">Class average</th><th className="num">Highest</th><th /></tr></thead>
            <tbody>{data.assessments.map((a: Json) => (
              <tr key={a.id}>
                <td><strong>{a.name}</strong></td>
                <td className="small">{a.held_on ? fmt.date(a.held_on) : "Not held yet"}</td>
                <td className="num">{a.weight_pct}%</td>
                <td className="num">{a.excused ? "Excused" : a.score === null ? (a.held_on ? "Not recorded" : "—") : `${a.score} / ${a.max_marks}`}</td>
                <td className="num">{a.class_avg ?? "—"}</td>
                <td className="num">{a.class_max ?? "—"}</td>
                <td>{a.analysis ? <Link className="btn sm" href={`/student/assessments/${a.id}`}>Question-wise review</Link> : null}</td>
              </tr>))}</tbody>
          </table>
        </Card>
      ) : null}

      {tab === "attendance" ? (
        <div className="grid g3">
          <Card title="Your attendance">
            <div className="stack">
              <div className="row between small"><span>{att.present} of {att.total} classes</span><strong>{fmt.pct(att.pct)}</strong></div>
              <Meter value={att.pct} tone={att.pct < 75 ? "danger" : undefined} />
              <p className="small text-2">{att.pct < 75 ? `Below the 75% requirement. Attend the remaining classes to stay eligible for the end-semester exam.` : "You meet the 75% requirement."}</p>
              <h4 style={{ marginTop: 8 }}>Mark attendance in class</h4>
              <p className="small muted">When your professor starts attendance, a 6-digit code appears on the projector for 5 minutes.</p>
              <CheckIn code={c.code} />
            </div>
          </Card>
          <Card title="Class by class" className="span2">
            <div className="att-grid">
              {att.sessions.map((s: Json) => (
                <span key={s.date} className={`att ${s.status}`} title={`${fmt.date(s.date)}: ${s.status}`}>
                  <span className="d">{s.date.slice(8)}</span><span className="m">{new Date(s.date).toLocaleDateString("en-IN", { month: "short" })}</span>
                </span>))}
            </div>
            <div className="row small muted" style={{ marginTop: 10 }}>
              <span className="att present mini" />Present <span className="att late mini" />Late <span className="att absent mini" />Absent <span className="att excused mini" />Excused
            </div>
          </Card>
        </div>
      ) : null}

      {tab === "about" ? <Catalog c={c} /> : null}
      <p className="small muted"><CalendarCheck size={13} aria-hidden /> End-semester examinations run 14–21 December. Check the <Link href="/calendar">academic calendar</Link> for your paper dates.</p>
    </>
  );
}

export default function Page({ params }: { params: Promise<{ code: string }> }) {
  const { code } = use(params);
  return <Suspense fallback={<Loading />}><CoursePage code={code.toUpperCase()} /></Suspense>;
}
