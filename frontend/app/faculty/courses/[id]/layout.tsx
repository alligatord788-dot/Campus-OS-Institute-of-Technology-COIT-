"use client";
import Link from "next/link";
import { useParams, usePathname } from "next/navigation";
import type { Json } from "@/lib/api";
import { useApi } from "@/lib/hooks";
import { Card, Empty } from "@/components/ui";

const TABS = [["", "Students & risk"], ["/attendance", "Attendance"], ["/marks", "Marks"], ["/materials", "Study materials"], ["/grading", "Grading"], ["/feedback", "Feedback"]];

export default function CourseLayout({ children }: { children: React.ReactNode }) {
  const { id } = useParams<{ id: string }>();
  const path = usePathname();
  const { data, error } = useApi<Json>(`/api/faculty/courses/${id}/attendance`);
  const base = `/faculty/courses/${id}`;
  if (error?.status === 404) {
    return (
      <Card>
        <Empty title="You don't teach this course" line="Professors can open only the course offerings assigned to them. The server returned 404 for this one."
          action={<Link className="btn" href="/faculty">Back to my courses</Link>} />
      </Card>
    );
  }
  const c = data?.course;
  return (
    <>
      <div className="page-head">
        <div>
          <div className="small muted"><Link href="/faculty">My courses</Link> /</div>
          <h1>{c ? `${c.code} · ${c.title}` : "…"}</h1>
          {c ? <p className="sub">{c.term} · Section {c.section} · {data.students.length} students</p> : null}
        </div>
      </div>
      <nav className="tabs" aria-label="Course sections">
        {TABS.map(([suf, label]) => {
          const href = base + suf;
          const active = suf === "" ? path === base || path.startsWith(base + "/students") : path.startsWith(href);
          return <Link key={suf} href={href} aria-current={active ? "page" : undefined}>{label}</Link>;
        })}
      </nav>
      {children}
    </>
  );
}
