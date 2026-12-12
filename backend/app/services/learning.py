"""Learning paths: long-horizon (role gaps) and short-horizon (a weak course or an opportunity), with a quiz (§10.3)."""
from __future__ import annotations

import json
import random
from functools import lru_cache

from ..config import settings
from ..llm.router import get_router
from ..llm.schemas import LearningPlanOut
from .skills import label, norm, tokens


@lru_cache(maxsize=1)
def resources() -> list[dict]:
    return json.loads((settings.reference_dir / "resources.json").read_text(encoding="utf-8"))["resources"]


@lru_cache(maxsize=1)
def bank() -> list[dict]:
    return json.loads((settings.reference_dir / "question_bank.json").read_text(encoding="utf-8"))["questions"]


def resources_for(skill: str, k: int = 2) -> list[dict]:
    exact = [r for r in resources() if r["skill"] == skill]
    if not exact:
        t = tokens(label(skill)) | tokens(skill.replace("_", " "))
        exact = [r for r in resources() if t & (tokens(r["title"]) | tokens(label(r["skill"])))]
    exact.sort(key=lambda r: (r["level"] != "beginner", r.get("est_hours", 99)))
    return [{"title": r["title"], "url": r["url"], "provider": r["provider"], "hours": r.get("est_hours")} for r in exact[:k]]


def _quiz_from_topics(topics: list[str], title: str) -> list[dict]:
    """Deterministic concept-check quiz when no LLM is available: identify which topic belongs to the course."""
    rng = random.Random(norm(title))
    distractors = ["Agile sprint planning", "Brand positioning", "Double-entry bookkeeping", "Musical counterpoint",
                   "Cell membrane transport", "Contract law basics", "Copywriting", "Plate tectonics"]
    out = []
    for t in topics[:5]:
        opts = rng.sample(distractors, 3) + [t]
        rng.shuffle(opts)
        out.append({"question": f"Which of these is a topic you should revise for {title}?", "options": opts,
                    "answer_index": opts.index(t), "explanation": f"{t} is part of the {title} syllabus."})
    return out


def long_plan(ctx: dict, role: dict) -> tuple[dict, dict]:
    gaps = role["gaps"][:4] or [{"skill": s["skill"], "label": s["label"]} for s in role["have"][:2]]

    def fb() -> dict:
        items = []
        for i, g in enumerate(gaps):
            items.append({"title": f"Weeks {2 * i + 1}-{2 * i + 2}: {g['label']}", "focus": g["label"],
                          "tasks": [f"Finish the first modules of a {g['label']} course", f"Build a small project that uses {g['label']}",
                                    "Write a 5-line note on what you learned and add it to your resume"],
                          "resources": resources_for(g["skill"])})
        return {"title": f"8-week path to {role['title']}", "horizon": "long",
                "summary": f"Closes the top {len(gaps)} skill gaps for {role['title']} (current fit {role['fit_pct']}%).",
                "items": items, "quiz": []}

    res = get_router().generate(
        "learning_long",
        "Create an 8-week learning path for a student. Use ONLY the resources provided (title and url exactly as given). "
        "Each item: title, focus, 3 tasks, resources. No quiz needed.",
        f"Target role: {role['title']} (fit {role['fit_pct']}%)\nGaps: {[g['label'] for g in gaps]}\n"
        f"Resources: {[{'skill': g['label'], 'resources': resources_for(g['skill'])} for g in gaps]}\nStudent semester: {ctx.get('semester')}",
        LearningPlanOut, fb)
    return res.data.model_dump(), res.meta()


def short_plan_course(course: dict, weak_factors: list[str], days_left: int = 14) -> tuple[dict, dict]:
    topics = course.get("topics") or []

    def fb() -> dict:
        items, n = [], max(1, len(topics))
        per = max(1, days_left // n)
        for i, t in enumerate(topics):
            items.append({"title": f"Days {i * per + 1}-{min(days_left, (i + 1) * per)}: {t}", "focus": t,
                          "tasks": [f"Re-read your notes on {t} and list 3 key equations or ideas",
                                    f"Solve 5 past-paper problems on {t}", "Check answers and note mistakes"],
                          "resources": []})
        return {"title": f"{days_left}-day plan: {course['title']}", "horizon": "short",
                "summary": f"Targets {course['title']} topics before the end-sem. Focus areas: {', '.join(weak_factors) or 'all topics'}.",
                "items": items, "quiz": _quiz_from_topics(topics, course["title"])}

    res = get_router().generate(
        "learning_short",
        "Create a short revision plan (one item per topic) and a 5-question multiple-choice quiz that checks real understanding "
        "of the course topics. Each quiz question has 4 options and answer_index.",
        f"Course: {course['title']} ({course['code']})\nTopics: {topics}\nWeak signals: {weak_factors}\nDays left: {days_left}",
        LearningPlanOut, fb)
    return res.data.model_dump(), res.meta()


def short_plan_opportunity(opp: dict, missing: list[str]) -> tuple[dict, dict]:
    def fb() -> dict:
        items = [{"title": f"Week {i + 1}: {m}", "focus": m,
                  "tasks": [f"Learn the basics of {m}", f"Apply {m} in a mini-project relevant to '{opp['title']}'",
                            "Add the result to your resume"], "resources": resources_for(m)} for i, m in enumerate(missing[:4])]
        return {"title": f"Prepare for: {opp['title']}", "horizon": "short",
                "summary": f"Covers the {len(missing)} skills this opportunity asks for that your profile does not show yet.",
                "items": items or [{"title": "You already cover the listed skills", "focus": "Application",
                                    "tasks": ["Tailor your resume to the description", "Practise a mock interview"], "resources": []}],
                "quiz": []}

    res = get_router().generate(
        "learning_opportunity", "Create a 2-4 week preparation plan for the missing skills of an opportunity. No quiz needed.",
        f"Opportunity: {opp['title']} at {opp['organisation']}\nMissing skills: {missing}", LearningPlanOut, fb)
    return res.data.model_dump(), res.meta()
