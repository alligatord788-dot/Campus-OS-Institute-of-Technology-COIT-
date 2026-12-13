"""Public institute site: profile, news, academic calendar and the B.Tech admission-chance checker (no sign-in)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from ..services import admission as AD

router = APIRouter(prefix="/api/public", tags=["public"])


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
