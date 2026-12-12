"""Public admission assistant for aspirants (no sign-in). Guidance only, from official closing ranks."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..llm.router import get_router
from ..llm.schemas import AdmissionPlanOut
from ..services import admission as AD

router = APIRouter(prefix="/api/public", tags=["public"])


@router.get("/admissions/options")
def options() -> dict:
    g = AD.josaa_groups()
    return {"jee_categories": AD.JOSAA_CATS, "genders": AD.GENDERS,
            "institute_types": sorted(g["institute_type"].unique().tolist()),
            "branches": ["Computer Science", "Electronics", "Electrical", "Mechanical", "Chemical", "Civil", "Mathematics",
                         "Data Science", "Artificial Intelligence", "Metallurgical", "Aerospace", "Biotechnology"],
            "neet_categories": sorted(AD.mcc()["category"].dropna().unique().tolist())}


@router.get("/admissions/jee")
def jee(rank: int = Query(gt=0, lt=2_000_000), category: str = "OPEN", gender: str = "Gender-Neutral",
        home_state: str | None = None, branches: str | None = None, institute_types: str | None = None, exam: str = "main",
        explain: bool = False) -> dict:
    if category not in AD.JOSAA_CATS or gender not in AD.GENDERS or exam not in ("main", "advanced"):
        raise HTTPException(400, "Unknown category or gender pool")
    res = AD.jee_options(rank, category, gender, home_state, [b for b in (branches or "").split(",") if b] or None,
                         [t for t in (institute_types or "").split(",") if t] or None, exam)
    if explain:
        c = res["counts"]

        def fb() -> dict:
            return {"summary": f"With rank {rank} ({category}), we found {c['Safe']} safe, {c['Target']} target and {c['Reach']} reach "
                               "seat groups in the last three JoSAA final rounds.",
                    "tips": ["Fill reach options first, then targets, then safe choices — JoSAA allots the highest preference you clear.",
                             "Add at least 5 safe options so you are very likely to get some seat.",
                             "Check home-state quota seats at NITs in your state; they often close at higher ranks."]}
        out = get_router().generate("admission_plan", "Explain admission chances to an Indian JEE aspirant in plain words. Use only the "
                                    "numbers given. Give at most 4 practical choice-filling tips. Never promise admission.",
                                    f"JEE {exam.title()} rank {rank}, category {category}, gender pool {gender}. Counts {c}. "
                                    f"Top options: {res['options'][:8]}", AdmissionPlanOut, fb)
        res["explanation"] = {**out.data.model_dump(), "ai": out.meta()}
    return res


@router.get("/admissions/neet")
def neet(rank: int = Query(gt=0, lt=3_000_000), category: str = "OPEN", course: str = "MBBS") -> dict:
    return AD.neet_options(rank, category, course)
