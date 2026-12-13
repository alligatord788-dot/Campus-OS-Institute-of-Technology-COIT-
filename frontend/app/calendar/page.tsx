"use client";
import { useState } from "react";
import { useApi } from "@/lib/hooks";
import type { Json } from "@/lib/api";
import { KIND_LABEL, SitePage, rangeLabel } from "@/components/site";
import { ErrorState, Loading } from "@/components/ui";

const FILTERS = ["all", "exam", "holiday", "teaching", "registration", "deadline", "break", "event"];

export default function Calendar() {
  const [year, setYear] = useState<string | null>(null);
  const [kind, setKind] = useState("all");
  const { data, error } = useApi<Json>(`/api/public/calendar${year ? `?year=${year}` : ""}`);
  return (
    <SitePage>
      <div className="page-intro">
        <h1>Academic calendar</h1>
        <p>Semester dates, examinations, holidays and registration deadlines, as notified by the Academic Section.</p>
      </div>
      {error ? <ErrorState error={error} /> : !data ? <Loading /> : (
        <div className="stack" style={{ gap: 22 }}>
          <div className="row between">
            <div className="tabs" role="tablist" aria-label="Academic year">
              {data.years.map((y: string) => <button key={y} role="tab" aria-selected={data.year === y} onClick={() => setYear(y)} type="button">{y}</button>)}
            </div>
            <div className="row" role="group" aria-label="Show">
              {FILTERS.map((f) => (
                <button key={f} className={`chip ${kind === f ? "primary" : "outline"}`} style={{ cursor: "pointer" }} onClick={() => setKind(f)} type="button" aria-pressed={kind === f}>
                  {f === "all" ? "Everything" : KIND_LABEL[f]}
                </button>
              ))}
            </div>
          </div>
          {data.semesters.map((s: Json) => {
            const evs = s.events.filter((e: Json) => kind === "all" || e.kind === kind);
            return (
              <section key={s.name} className="cal-sem">
                <header className="row between">
                  <h2>{s.name}, {data.year}</h2>
                  <span className="small muted">{rangeLabel(s.from, s.to)} · {s.holidays} holiday{s.holidays === 1 ? "" : "s"}{s.current ? " · current semester" : ""}</span>
                </header>
                {evs.length === 0 ? <p className="small muted">Nothing of this type in {s.name}.</p> : (
                  <ol className="cal-list">
                    {evs.map((e: Json) => {
                      const past = (e.end || e.start) < data.today;
                      const now = e.start <= data.today && (e.end || e.start) >= data.today;
                      return (
                        <li key={e.id} className="cal-row" data-kind={e.kind} data-past={past || undefined}>
                          <span className="when">{rangeLabel(e.start, e.end)}</span>
                          <span className="what">{e.title}{now ? <span className="chip primary" style={{ marginLeft: 8 }}>Now</span> : null}</span>
                          <span className={`chip ${e.kind === "holiday" ? "accent" : e.kind === "exam" ? "risk" : "outline"}`}>{KIND_LABEL[e.kind]}</span>
                        </li>
                      );
                    })}
                  </ol>
                )}
              </section>
            );
          })}
        </div>
      )}
    </SitePage>
  );
}
