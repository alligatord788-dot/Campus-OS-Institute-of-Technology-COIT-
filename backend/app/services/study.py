"""Study chat: a course tutor grounded in the course's own materials, with web search when the materials run out.

Order of preference for each question:
1. Strong matches in the course materials -> answer from them and cite [M1], [M2] ...
2. Web search on (default) -> Gemini with Grounding with Google Search, citing web pages.
3. General answer from the model, clearly marked as not from the course materials.
4. No model reachable -> the most relevant passages from the materials, quoted as they are.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..llm.router import data_block, get_router
from ..llm.schemas import StudyAnswerOut
from ..models import ChatMessage, ChatThread, Course
from .retrieval import search

TUTOR = ("You are a patient university tutor for the course {course}. Explain step by step, show formulas in plain text "
         "(for example q'' = -k dT/dx) with units, and use a short worked example when it helps. Keep answers under 250 words "
         "unless the student asks for more. If the student asks to practise, give one question at a time and wait for their answer. "
         "Do not do graded assignments for the student; guide them instead.")


def _history(db: Session, thread: ChatThread, limit: int = 6) -> str:
    msgs = list(db.scalars(select(ChatMessage).where(ChatMessage.thread_id == thread.id).order_by(ChatMessage.id.desc()).limit(limit)))
    return "\n".join(f"{'Student' if m.role == 'user' else 'Tutor'}: {m.text[:600]}" for m in reversed(msgs))


def answer(db: Session, thread: ChatThread, text: str, course: Course | None, topic: str, web: bool) -> dict:
    router = get_router()
    history = _history(db, thread)
    last_user = next((line for line in reversed(history.splitlines()) if line.startswith("Student:")), "")
    hits = search(db, course.id, f"{text} {last_user[9:200]}", k=5) if course else []
    strong = [h for h in hits if h["strong"]]
    label = f"{course.code} {course.title}" if course else topic
    system = TUTOR.format(course=label)

    if strong:
        ctx = "\n\n".join(f"[M{i + 1}] {h['material']} – {h['heading']}\n{h['text']}" for i, h in enumerate(strong))
        user = (f"Conversation so far:\n{history or '(none)'}\n\nCourse material excerpts:\n{data_block('materials', ctx, 5000)}\n\n"
                f"Student question: {data_block('question', text, 1500)}\n\nAnswer using the excerpts and cite them as [M1], [M2]. "
                "If the excerpts do not cover part of the question, say so briefly and answer from general knowledge. "
                "List the numbers you cited in 'cited' and suggest up to 3 short follow-up questions.")

        def fb() -> dict:
            top = strong[0]
            return {"answer": f"From {top['material']} ({top['heading']}):\n\n{top['text']}", "cited": [1], "followups": []}
        r = router.generate("study_chat", system, user, StudyAnswerOut, fb, temperature=0.3, cache=False)
        sources = [{"kind": "material", "n": i + 1, "material_id": h["material_id"], "title": h["material"], "heading": h["heading"]}
                   for i, h in enumerate(strong) if (i + 1) in (r.data.cited or [1])] or \
                  [{"kind": "material", "n": 1, "material_id": strong[0]["material_id"], "title": strong[0]["material"], "heading": strong[0]["heading"]}]
        return {"text": r.data.answer, "sources": sources, "followups": r.data.followups, "ai": r.meta(), "mode": "materials"}

    if web:
        weak = "\n\n".join(f"{h['material']} – {h['heading']}: {h['text'][:500]}" for h in hits[:2])
        user = (f"Conversation so far:\n{history or '(none)'}\n\n"
                + (f"Possibly related course notes:\n{weak}\n\n" if weak else "")
                + f"Student question: {text}\n\nSearch the web if it helps, then answer for an undergraduate engineering student.")
        g = router.grounded(system, user)
        if g:
            return {"text": g["text"], "sources": [{"kind": "web", **s} for s in g["sources"]], "followups": [],
                    "search_entry": g["search_entry"],
                    "ai": {"provider": g["provider"], "model": g["model"], "latency_ms": g["latency_ms"], "degraded": False, "cache_hit": False},
                    "mode": "web"}

    user = (f"Conversation so far:\n{history or '(none)'}\n\nStudent question: {data_block('question', text, 1500)}\n\n"
            "This topic is not in the course materials. Answer from general knowledge and start with one sentence saying so.")

    def fb2() -> dict:
        if hits:
            h = hits[0]
            return {"answer": f"I can't reach the AI service right now. The closest course material is {h['material']} ({h['heading']}):\n\n{h['text']}",
                    "cited": [], "followups": []}
        return {"answer": "I can't reach the AI service right now, and this topic isn't in the course materials yet. "
                          "Try again in a minute, or ask your instructor to upload notes on it.", "cited": [], "followups": []}
    r = router.generate("study_chat_general", system, user, StudyAnswerOut, fb2, temperature=0.3, cache=False)
    return {"text": r.data.answer, "sources": [], "followups": r.data.followups, "ai": r.meta(), "mode": "general"}


def touch(thread: ChatThread, first_text: str) -> None:
    thread.updated_at = datetime.now()
    if thread.title == "New conversation":
        t = " ".join(first_text.split())
        thread.title = (t[:57] + "…") if len(t) > 58 else t
