"use client";
import Link from "next/link";
import { use, useState } from "react";
import { ArrowLeft, BookOpenText } from "lucide-react";
import { fmt, type Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { PlanSteps, Quiz } from "@/components/plan";
import { StudyChat } from "@/components/study";
import { AiMeta, ErrorState, Loading } from "@/components/ui";

export default function PathPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { data, error, reload } = useApi<Json>(`/api/student/learning/${id}`);
  const [chat, setChat] = useState(true);
  if (error) return <ErrorState error={error} notFound="This plan doesn't exist" />;
  if (!data) return <Loading rows={4} />;
  const starters = [`Where should I start with ${data.goal}?`, `Quiz me on ${data.items[0]?.focus ?? data.goal}`, "Explain the hardest topic in this plan simply"];
  return (
    <div className={chat ? "study-layout" : ""}>
      <div className={chat ? "study-left" : "stack"}>
        <Link href="/student/learning" className="small"><ArrowLeft size={13} aria-hidden /> All plans</Link>
        <div className="course-head">
          <div>
            <p className="small muted">{data.settings ? `${data.settings.days} days · about ${data.settings.hours_per_week} hours a week · ${data.settings.level}` : data.horizon === "short" ? "Short plan" : "8-week path"} · made {fmt.date(data.created_at)}</p>
            <h1>{data.title}</h1>
          </div>
          <div className="row"><AiMeta ai={data.ai} />{!chat ? <button className="btn primary" onClick={() => setChat(true)} type="button"><BookOpenText size={15} />Study with the tutor</button> : null}</div>
        </div>
        <p className="text-2">{data.summary}</p>
        {data.course_code ? <p className="small"><Link href={`/student/courses/${data.course_code}`}>Open {data.course_code} notes and past papers</Link></p> : null}
        <PlanSteps items={data.items} />
        {data.quiz?.length ? (<section className="card"><h3 style={{ marginBottom: 10 }}>Check your understanding</h3><Quiz path={data} onDone={reload} /></section>) : null}
      </div>
      {chat ? <StudyChat scope="path" refId={String(data.path_id)} title={data.goal} starters={starters} onClose={() => setChat(false)} /> : null}
    </div>
  );
}
