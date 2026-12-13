"use client";
import { useState } from "react";
import { useApi } from "@/lib/hooks";
import { fmt, type Json } from "@/lib/api";
import { SitePage } from "@/components/site";
import { ErrorState, Loading } from "@/components/ui";

const CATS = ["", "academics", "research", "placements", "sports", "culture", "campus"];

export default function News() {
  const [cat, setCat] = useState("");
  const { data, error } = useApi<Json>(`/api/public/news${cat ? `?category=${cat}` : ""}`);
  return (
    <SitePage>
      <div className="page-intro">
        <h1>News</h1>
        <p>Announcements from the institute: academics, research, placements, sports and campus life.</p>
      </div>
      <div className="row" role="group" aria-label="Category" style={{ marginBottom: 18 }}>
        {CATS.map((c) => (
          <button key={c || "all"} className={`chip ${cat === c ? "primary" : "outline"}`} style={{ cursor: "pointer" }} onClick={() => setCat(c)} type="button" aria-pressed={cat === c}>
            {c ? fmt.title(c) : "All news"}
          </button>
        ))}
      </div>
      {error ? <ErrorState error={error} /> : !data ? <Loading /> : (
        <div className="news-page">
          {data.news.map((n: Json) => (
            <article key={n.id} id={`n${n.id}`} className="news-item">
              <div className="small muted">{fmt.date(n.published_on)} · {fmt.title(n.category)}{n.pinned ? " · Pinned" : ""}</div>
              <h2>{n.title}</h2>
              <p className="lede">{n.summary}</p>
              {n.body ? <p className="text-2">{n.body}</p> : null}
            </article>
          ))}
          {data.news.length === 0 ? <p className="muted">No news in this category yet.</p> : null}
        </div>
      )}
    </SitePage>
  );
}
