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


# ---------------------------------------------------------------- personalised paths (student chooses goal, length and focus)
TRACKS = {
    "SQL": ["SELECT, WHERE and ORDER BY", "Joins (inner, left, self)", "GROUP BY and HAVING", "Subqueries and CTEs",
            "Window functions", "Indexes and query plans"],
    "DSA": ["Arrays, strings and hashing", "Two pointers and sliding window", "Stacks, queues and monotonic stacks",
            "Binary search", "Trees and binary search trees", "Graphs: BFS, DFS and shortest paths", "Dynamic programming"],
    "Aptitude": ["Percentages, ratios and averages", "Time, speed and work", "Permutations and probability",
                 "Data interpretation", "Logical reasoning puzzles"],
    "Python for data": ["Core Python and functions", "NumPy arrays", "pandas: cleaning and grouping", "Plotting with matplotlib",
                        "A small end-to-end analysis"],
    "System design basics": ["Requirements and estimates", "Load balancing and caching", "Databases and sharding",
                             "Queues and async work", "Designing a URL shortener"],
}
FOCUS_TASKS = {
    "theory": "Read and summarise the theory of {t} in your own words (one page)",
    "practice": "Solve {n} practice problems on {t}, from easy to hard",
    "pyq": "Attempt previous-year exam questions on {t} under time limits",
    "quiz": "Take a 10-minute self-quiz on {t} and note every mistake",
    "projects": "Apply {t} in a small project or notebook and push it to GitHub",
    "revision": "Make a one-page formula and concept sheet for {t}",
}


def _soft(t: str) -> str:
    """Lower-case the first word for use mid-sentence, but keep acronyms such as SQL, DSA or CTEs."""
    first, _, rest = t.partition(" ")
    if sum(ch.isupper() for ch in first) > 1:
        return t
    return first[:1].lower() + first[1:] + ((" " + rest) if rest else "")


def custom_plan(goal: str, topics: list[str], days: int, hours_per_week: int, focus: list[str], level: str,
                notes: str, resources: dict[str, list[dict]]) -> tuple[dict, dict]:
    focus = [f for f in focus if f in FOCUS_TASKS] or ["theory", "practice"]
    unit = "Day" if days <= 21 else "Week"
    blocks = days if unit == "Day" else max(1, round(days / 7))
    per_block = max(1, blocks // max(1, len(topics))) if topics else blocks
    n_problems = {"beginner": 5, "intermediate": 8, "advanced": 12}.get(level, 8)

    def fb() -> dict:
        items = []
        start = 1
        for i, t in enumerate(topics):
            end = blocks if i == len(topics) - 1 else min(blocks, start + per_block - 1)
            if start > blocks:
                break
            span = f"{unit} {start}" if start == end else f"{unit}s {start}–{end}"
            items.append({"title": f"{span}: {t}", "focus": t,
                          "tasks": [FOCUS_TASKS[f].format(t=_soft(t), n=n_problems) for f in focus][:4],
                          "resources": resources.get(t, [])})
            start = end + 1
        quiz = _quiz_from_topics(topics, goal) if "quiz" in focus else []
        return {"title": f"{days}-day plan: {goal}", "horizon": "short" if days <= 30 else "long",
                "summary": f"{len(items)} blocks over {days} days at about {hours_per_week} hours a week, focused on "
                           f"{', '.join(focus)}. Level: {level}.", "items": items, "quiz": quiz}

    res = get_router().generate(
        "learning_custom",
        "Create a personalised study plan. Split the time into consecutive blocks labelled by day (for plans up to 21 days) or week. "
        "Use the topics in order, match tasks to the requested focus types only, size the work to the stated hours per week and "
        "level, and include a 5-question multiple-choice quiz only if 'quiz' is in the focus list (4 options each, answer_index). "
        "Use only the resources provided, with title and url exactly as given.",
        f"Goal: {goal}\nTopics: {topics}\nLength: {days} days\nHours per week: {hours_per_week}\nFocus: {focus}\nLevel: {level}\n"
        f"Student notes: {notes or '(none)'}\nResources: {resources}", LearningPlanOut, fb, cache=False)
    return res.data.model_dump(), res.meta()
