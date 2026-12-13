"use client";
import Link from "next/link";
import { use } from "react";
import { ArrowLeft, CheckCircle2, CircleAlert, CircleDot, MessageCircleQuestion } from "lucide-react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { ErrorState, Loading } from "@/components/ui";

const STATUS = {
  full: { icon: <CheckCircle2 size={16} aria-hidden />, text: "Full marks", cls: "ok" },
  partial: { icon: <CircleDot size={16} aria-hidden />, text: "Partly correct", cls: "watch" },
  missed: { icon: <CircleAlert size={16} aria-hidden />, text: "No marks", cls: "risk" },
} as const;

export default function Analysis({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data, error } = useApi<Json>(`/api/student/assessments/${id}`);
  if (error) return <ErrorState error={error} notFound="No question-wise review for this assessment" />;
  if (!data) return <Loading rows={4} />;
  const a = data.assessment;
  const pct = (a.score / a.max_marks) * 100;
  return (
    <>
      <Link href={`/student/courses/${data.course.code}#marks`} className="small"><ArrowLeft size={13} aria-hidden /> {data.course.code} {data.course.title}</Link>
      <div className="course-head">
        <div>
          <p className="small muted">{fmt.date(a.held_on)} · {a.weight_pct}% of the course</p>
          <h1>{a.name}: question-wise review</h1>
        </div>
        <div className="score-badge">
          <span className="serif">{a.score}<small>/{a.max_marks}</small></span>
          <span className="small muted">class average {a.class_avg}</span>
        </div>
      </div>

      {data.revise.length ? (
        <div className="notice warn">
          <CircleAlert size={18} aria-hidden style={{ flex: "none", marginTop: 2 }} />
          <div>You scored {pct.toFixed(0)}%. Most marks were lost on <strong>{data.revise.map((r: Json) => `${r.topic} (Q${r.qno})`).join(" and ")}</strong>.
            Read the model answers below, then practise the same topic with the course tutor.</div>
        </div>
      ) : <div className="notice ok"><CheckCircle2 size={18} aria-hidden /> Full marks on every question. Well done.</div>}

      <div className="stack" style={{ gap: 14 }}>
        {data.questions.map((q: Json) => {
          const s = STATUS[q.status as keyof typeof STATUS];
          const ask = encodeURIComponent(`In ${a.name}, Q${q.qno} asked: "${q.text}" I scored ${q.scored}/${q.max_marks}. Explain the correct approach step by step and give me a similar question to practise.`);
          return (
            <article key={q.qno} className={`card qcard ${q.status}`}>
              <div className="row between" style={{ alignItems: "flex-start" }}>
                <div style={{ minWidth: 0, flex: 1 }}>
                  <p className="small muted">Question {q.qno} · {q.topic}</p>
                  <p className="qtext">{q.text}</p>
                </div>
                <div className="qscore">
                  <strong className="serif">{q.scored}<small>/{q.max_marks}</small></strong>
                  <span className={`chip ${s.cls}`}>{s.icon}{s.text}</span>
                </div>
              </div>
              <div className="qbars" aria-label={`You ${q.scored} of ${q.max_marks}; class average ${q.class_avg}`}>
                <span className="small">You</span><div className="meter"><i style={{ width: `${(q.scored / q.max_marks) * 100}%` }} /></div>
                <span className="small">Class</span><div className="meter"><i style={{ width: `${(q.class_avg / q.max_marks) * 100}%`, background: "var(--border-strong)" }} /></div>
              </div>
              <div className="grid g2" style={{ marginTop: 4 }}>
                <div className="answer-box"><h4>Model answer</h4><p className="small">{q.model_answer}</p></div>
                {q.common_mistake ? <div className="answer-box warn"><h4>Where marks are usually lost</h4><p className="small">{q.common_mistake}</p></div> : null}
              </div>
              {q.status !== "full" ? (
                <Link className="btn sm" style={{ alignSelf: "flex-start" }} href={`/student/courses/${data.course.code}?study=1&ask=${ask}`}>
                  <MessageCircleQuestion size={14} />Work through this with the tutor
                </Link>
              ) : null}
            </article>
          );
        })}
      </div>
      <p className="small muted">{data.note}</p>
    </>
  );
}
