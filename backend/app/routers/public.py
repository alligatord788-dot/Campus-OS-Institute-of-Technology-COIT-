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


# ---------------------------------------------------------------- the institute's public site
from datetime import date as _date  # noqa: E402

from fastapi import Depends  # noqa: E402
from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from ..config import settings  # noqa: E402
from ..db import get_db  # noqa: E402
from ..models import CalendarEvent, NewsItem, Setting  # noqa: E402


def _today() -> _date:
    return _date(2026, 12, 12) if settings.demo_mode else _date.today()


def _news(n: NewsItem, full: bool = False) -> dict:
    d = {"id": n.id, "title": n.title, "summary": n.summary, "category": n.category, "published_on": n.published_on.isoformat(), "pinned": n.pinned}
    if full:
        d["body"] = n.body
    return d


def _event(e: CalendarEvent) -> dict:
    return {"id": e.id, "academic_year": e.academic_year, "semester": e.semester, "kind": e.kind, "title": e.title,
            "start": e.start.isoformat(), "end": e.end.isoformat() if e.end else None}


@router.get("/institute")
def institute(db: Session = Depends(get_db)) -> dict:
    s = db.get(Setting, "institute")
    today = _today()
    news = db.scalars(select(NewsItem).where(NewsItem.status == "published").order_by(NewsItem.pinned.desc(), NewsItem.published_on.desc()).limit(4))
    upcoming = db.scalars(select(CalendarEvent).where((CalendarEvent.end >= today) | ((CalendarEvent.end.is_(None)) & (CalendarEvent.start >= today)))
                          .order_by(CalendarEvent.start).limit(5))
    years = sorted({y for y, in db.execute(select(CalendarEvent.academic_year).distinct())}, reverse=True)
    return {"profile": s.value_json if s else {}, "today": today.isoformat(), "news": [_news(n) for n in news],
            "upcoming": [_event(e) for e in upcoming], "calendar_years": years}


@router.get("/news")
def news_list(category: str | None = None, db: Session = Depends(get_db)) -> dict:
    q = select(NewsItem).where(NewsItem.status == "published")
    if category:
        q = q.where(NewsItem.category == category)
    return {"news": [_news(n, True) for n in db.scalars(q.order_by(NewsItem.pinned.desc(), NewsItem.published_on.desc()))]}


@router.get("/calendar")
def calendar(year: str | None = None, db: Session = Depends(get_db)) -> dict:
    years = sorted({y for y, in db.execute(select(CalendarEvent.academic_year).distinct())}, reverse=True)
    if not years:
        return {"years": [], "year": None, "semesters": [], "today": _today().isoformat()}
    today = _today()
    year = year if year in years else ("2026-27" if "2026-27" in years else years[0])
    rows = list(db.scalars(select(CalendarEvent).where(CalendarEvent.academic_year == year).order_by(CalendarEvent.start)))
    sems: dict[str, list] = {}
    for e in rows:
        sems.setdefault(e.semester, []).append(_event(e))
    out = []
    for name, evs in sems.items():
        first = min(e["start"] for e in evs)
        last = max(e["end"] or e["start"] for e in evs)
        out.append({"name": name, "from": first, "to": last, "events": evs,
                    "holidays": sum(1 for e in evs if e["kind"] == "holiday"), "current": first <= today.isoformat() <= last})
    return {"years": years, "year": year, "semesters": out, "today": today.isoformat()}


@router.get("/admissions/campus/options")
def campus_options() -> dict:
    cut = AD.campus_cutoffs()
    return {"categories": [c for c in AD.JOSAA_CATS if c in set(cut["category"])], "genders": AD.GENDERS,
            "programs": [{"code": c, "name": b, "seats": AD.CAMPUS_SEATS[c]} for c, b in AD.CAMPUS_PROGRAMS],
            "years": sorted({int(y) for y in cut["year"]})}


@router.get("/admissions/campus")
def campus_chances(rank: int = Query(gt=0, lt=300_000), category: str = "OPEN", gender: str = "Gender-Neutral") -> dict:
    if category not in AD.JOSAA_CATS or gender not in AD.GENDERS:
        raise HTTPException(400, "Unknown category or gender pool")
    return AD.campus_predict(rank, category, gender)
