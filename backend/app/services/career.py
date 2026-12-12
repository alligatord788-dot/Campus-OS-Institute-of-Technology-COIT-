"""Career guidance: role fit from the student's skill vector, gaps, and an AI narrative (BLUEPRINT §10.3)."""
from __future__ import annotations

from ..llm.router import get_router
from ..llm.schemas import CareerNarrativeOut
from .skills import has_skill, label, taxonomy


def role_fit(skills: dict[str, float], role: dict) -> dict:
    tot = sum(c["weight"] for c in role["core_skills"]) or 1
    have, gaps, got = [], [], 0.0
    for c in role["core_skills"]:
        s = has_skill(skills, c["skill"])
        got += c["weight"] * s
        (have if s >= 0.5 else gaps).append({"skill": c["skill"], "label": label(c["skill"]), "weight": c["weight"], "strength": round(s, 2)})
    gaps.sort(key=lambda g: (-g["weight"], g["strength"]))
    return {"role_id": role["id"], "title": role["title"], "family": role["family"], "summary": role["summary"],
            "fit_pct": round(100 * got / tot), "have": have, "gaps": gaps, "tools": role.get("tools", []),
            "entry_titles": role.get("entry_titles", []), "portfolio_signals": role.get("portfolio_signals", [])}


def recommend(skills: dict[str, float], goal: str | None, interests: list[str], limit: int = 6) -> list[dict]:
    out = []
    g = (goal or "").lower()
    for r in taxonomy()["roles"]:
        f = role_fit(skills, r)
        bonus = 12 if g and (r["title"].lower() in g or g.split(" (")[0] in r["title"].lower()) else 0
        bonus += 4 * sum(1 for i in interests if i.lower().split("/")[0] in (r["summary"] + r["family"]).lower())
        f["score"] = f["fit_pct"] + bonus
        f["goal_match"] = bonus >= 12
        out.append(f)
    out.sort(key=lambda x: -x["score"])
    return out[:limit]


def narrative(ctx: dict, top: list[dict]) -> tuple[dict, dict]:
    def fb() -> dict:
        best = top[0]
        gaps = ", ".join(g["label"] for g in best["gaps"][:3]) or "no major gaps"
        steps = [f"Close the gap in {g['label']} with one short course and one small project." for g in best["gaps"][:3]]
        steps.append(f"Aim for: {best['portfolio_signals'][0]}" if best["portfolio_signals"] else "Build one portfolio project.")
        return {"narrative": f"Your strongest match is {best['title']} at {best['fit_pct']}% skill fit. "
                             f"You already show {len(best['have'])} of its core skills; the main gaps are {gaps}.",
                "next_steps": steps[:5]}

    brief = [{"title": r["title"], "fit": r["fit_pct"], "gaps": [g["label"] for g in r["gaps"][:3]]} for r in top[:4]]
    res = get_router().generate(
        "career_narrative",
        "You are a campus career counsellor. Using only the facts given, explain in 3-4 sentences which role fits best and why, "
        "then give up to 5 concrete next steps for the next 8 weeks. Do not invent achievements.",
        f"Student: CGPA {ctx.get('cgpa')}, semester {ctx.get('semester')}, goal {ctx.get('career_goal')}, "
        f"interests {ctx.get('interests')}, skills {ctx.get('skills')}\nRole fits: {brief}",
        CareerNarrativeOut, fb)
    return res.data.model_dump(), res.meta()
