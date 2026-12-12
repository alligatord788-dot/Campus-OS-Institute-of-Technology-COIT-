"""Anonymous course feedback with a k-anonymity gate and AI summary (BLUEPRINT §10.4)."""
from __future__ import annotations

from collections import Counter
from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..llm.router import data_block, get_router
from ..llm.schemas import FeedbackSummaryOut
from ..models import CourseFeedback, FeedbackSubmission, FeedbackSummary, Offering
from .sentiment import score_text

RATING_KEYS = ("clarity", "pace", "difficulty", "support")
THEMES = {
    "pace": ["pace", "fast", "rushed", "speed", "time"],
    "worked examples / numericals": ["numerical", "example", "practice", "problems", "solved"],
    "lab setup": ["lab", "equipment", "instructions"],
    "slides and notes": ["slides", "notes", "revise"],
    "exam difficulty": ["mid-sem", "midsem", "exam", "quiz", "harder"],
    "derivations": ["derivation", "board"],
}
POSITIVE_THEMES = {
    "real-world examples": ["real", "plant", "industry", "examples"],
    "approachable instructor": ["approachable", "office hours", "helpful", "professor"],
    "well-structured tutorials": ["tutorial", "structured", "problem-solving", "clear"],
    "fair assignments": ["assignment", "fair"],
}


def submit(db: Session, offering_id: int, student_id: int, term_id: int, ratings: dict, comment: str) -> None:
    if db.scalar(select(FeedbackSubmission.id).where(FeedbackSubmission.offering_id == offering_id,
                                                     FeedbackSubmission.student_id == student_id)):
        raise HTTPException(409, "You have already submitted feedback for this course")
    clean = {k: int(ratings.get(k, 3)) for k in RATING_KEYS}
    if any(not 1 <= v <= 5 for v in clean.values()):
        raise HTTPException(400, "Ratings must be between 1 and 5")
    comment = (comment or "").strip()[:1000]
    label, score = score_text(comment)
    # Two separate rows on purpose: the submission proves one-per-student; the content carries no student link.
    db.add(FeedbackSubmission(offering_id=offering_id, student_id=student_id, submitted_on=date.today()))
    db.add(CourseFeedback(offering_id=offering_id, term_id=term_id, ratings_json=clean, comment=comment,
                          sentiment_label=label, sentiment_score=score))
    db.commit()


def _themes(comments: list[str], table: dict[str, list[str]]) -> list[str]:
    c = Counter()
    for t in comments:
        low = t.lower()
        for theme, kws in table.items():
            if any(k in low for k in kws):
                c[theme] += 1
    return [f"{k} (mentioned {v}×)" for k, v in c.most_common(4)]


def _fallback(rows: list[CourseFeedback], title: str) -> dict:
    neg = [r.comment for r in rows if r.sentiment_label in ("negative", "mixed")]
    pos = [r.comment for r in rows if r.sentiment_label in ("positive", "mixed")]
    struggles = _themes(neg, THEMES) or ["No recurring difficulty in the comments"]
    appreciations = _themes(pos, POSITIVE_THEMES) or ["No recurring positive theme in the comments"]
    tips = {"pace": "Slow the second half: add a 5-minute recap at the start of each lecture.",
            "worked examples / numericals": "Add two solved numericals per topic and share a practice sheet a week before tests.",
            "lab setup": "Publish lab instructions and equipment checklists 48 hours before each session.",
            "slides and notes": "Share a one-page summary per topic alongside the slides.",
            "exam difficulty": "Align quiz difficulty with the mid-sem and release a past-paper set.",
            "derivations": "Pair each derivation with one worked numerical showing how it is used."}
    sugg = [tips[s.split(" (")[0]] for s in struggles if s.split(" (")[0] in tips][:3]
    if not sugg:
        sugg = ["Keep the current format; run a short mid-term pulse survey to catch new issues early."]
    return {"struggles": struggles, "appreciations": appreciations, "suggestions": sugg,
            "one_line": f"{len(rows)} responses for {title}: students value {appreciations[0].split(' (')[0]} and find {struggles[0].split(' (')[0]} hardest."}


def view(db: Session, offering: Offering, regenerate: bool = False) -> dict:
    rows = list(db.scalars(select(CourseFeedback).where(CourseFeedback.offering_id == offering.id)))
    n = len(rows)
    k = settings.feedback_min_k
    if n < k:
        return {"released": False, "n_responses": n, "min_k": k,
                "message": f"Feedback appears once at least {k} students respond (now {n}). This protects anonymity."}
    dist = Counter(r.sentiment_label for r in rows)
    avg = {key: round(sum(r.ratings_json.get(key, 0) for r in rows) / n, 2) for key in RATING_KEYS}
    summ = db.scalar(select(FeedbackSummary).where(FeedbackSummary.offering_id == offering.id).order_by(FeedbackSummary.id.desc()))
    # Regenerate when responses change, on request, or when the last summary was a fallback (keys may now exist).
    if summ is None or summ.n_responses != n or regenerate or summ.degraded:
        comments = "\n".join(f"- {r.comment}" for r in rows if r.comment)
        res = get_router().generate(
            "feedback_summary",
            "You summarise anonymous course feedback for a professor. Be specific and kind. Paraphrase; never quote "
            "a comment verbatim and never guess who wrote it. Give at most 4 struggles, 4 appreciations, 3 concrete teaching suggestions.",
            f"Course: {offering.course.title}\nResponses: {n}\n" + data_block("comments", comments),
            FeedbackSummaryOut, lambda: _fallback(rows, offering.course.title), cache=not regenerate)
        if summ is None or summ.n_responses != n:
            summ = FeedbackSummary(offering_id=offering.id, n_responses=n)
            db.add(summ)
        summ.summary_json, summ.model, summ.degraded = res.data.model_dump(), f"{res.provider}:{res.model}", res.degraded
        db.commit()
    return {"released": True, "n_responses": n, "min_k": k, "sentiment": dict(dist), "avg_ratings": avg,
            "summary": summ.summary_json, "summary_meta": {"model": summ.model, "degraded": summ.degraded},
            "comments": sorted((r.comment for r in rows if r.comment), key=len)}
