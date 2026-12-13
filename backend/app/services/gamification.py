"""Study activity: XP, streaks, the activity heatmap and badges. Rankings use the campus score (campus_score.py)."""
from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ActivityLog, Badge, Rating

RANKS = [(0, "Novice", "newbie"), (1200, "Apprentice", "pupil"), (1400, "Practitioner", "specialist"),
         (1600, "Expert", "expert"), (1900, "Master", "cm"), (2100, "Grandmaster", "gm")]


def rank_for(rating: float) -> dict:
    cur = RANKS[0]
    for r in RANKS:
        if rating >= r[0]:
            cur = r
    idx = RANKS.index(cur)
    nxt = RANKS[idx + 1] if idx + 1 < len(RANKS) else None
    return {"name": cur[1], "tier": cur[2], "floor": cur[0], "next": nxt[1] if nxt else None, "next_at": nxt[0] if nxt else None}


def update_rating(db: Session, user_id: int, performance: float, difficulty: float = 1300) -> float:
    r = db.get(Rating, user_id)
    if r is None:
        r = Rating(user_id=user_id, rating=1200, tasks_done=0)
        db.add(r)
    k = 48 if r.tasks_done < 10 else 32
    expected = 1 / (1 + 10 ** ((difficulty - r.rating) / 400))
    r.rating = round(r.rating + k * (max(0.0, min(1.0, performance)) - expected), 1)
    r.tasks_done += 1
    return r.rating


def streak(days: set[date], today: date) -> dict:
    cur = 0
    d = today if today in days else today - timedelta(days=1)
    while d in days:
        cur += 1
        d -= timedelta(days=1)
    best = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        best = max(best, run)
        prev = d
    return {"current": cur, "best": best}


def profile(db: Session, user_id: int, today: date | None = None) -> dict:
    today = today or date.today()
    rows = db.execute(select(ActivityLog.occurred_on, func.sum(ActivityLog.xp)).where(ActivityLog.user_id == user_id)
                      .group_by(ActivityLog.occurred_on)).all()
    per_day = {d: int(x) for d, x in rows}
    r = db.get(Rating, user_id)
    rating = r.rating if r else 1200.0
    start = today - timedelta(days=364)
    heat = [{"date": (start + timedelta(days=i)).isoformat(), "xp": per_day.get(start + timedelta(days=i), 0)} for i in range(365)]
    badges = [b for b, in db.execute(select(Badge.badge_id).where(Badge.user_id == user_id))]
    st = streak(set(per_day), today)
    auto = []
    if st["best"] >= 7:
        auto.append("week_streak")
    if st["best"] >= 30:
        auto.append("month_streak")
    if rating >= 1600:
        auto.append("expert_rank")
    if sum(per_day.values()) >= 1000:
        auto.append("xp_1000")
    return {"rating": rating, "rank": rank_for(rating), "xp_total": sum(per_day.values()), "streak": st,
            "heatmap": heat, "badges": sorted(set(badges) | set(auto)), "tasks_done": r.tasks_done if r else 0}
