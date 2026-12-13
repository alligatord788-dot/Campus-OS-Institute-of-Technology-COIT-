"""Campus score: one transparent number for how well a student manages campus life, plus a score per area.

Weights follow how institutes actually reward students: academics first.
  Academics 40 · Technical & research 20 · Sports 15 · Cultural 15 · Leadership & service 10

Each area is scored 0-100. Academics comes from CGPA, attendance and steady study on the platform.
The other four areas come from verified activities, using the points table below, capped at 100 per
academic year so that nobody can grind one area to dominate the total. Campus score = Σ weight × area / 10
(0-1000).
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import ActivityLog, AttendanceRecord, AttendanceSession, CampusActivity, Enrollment, Offering, Student, Term, User
from . import academics as A

WEIGHTS = {"academic": 40, "technical": 20, "sports": 15, "cultural": 15, "leadership": 10}
AREA_LABEL = {"academic": "Academics", "technical": "Technical & research", "sports": "Sports", "cultural": "Cultural",
              "leadership": "Leadership & service"}
CAP = 100

LEVELS = {"institute": "Institute", "inter_institute": "Inter-institute", "national": "National", "international": "International"}
RESULTS = {"participation": "Participation", "bronze": "Third place", "silver": "Second place", "gold": "First place"}
# Points for competitions in sports and cultural events, by level and result.
COMPETITION = {
    "institute":       {"participation": 5,  "bronze": 10, "silver": 14, "gold": 20},
    "inter_institute": {"participation": 12, "bronze": 20, "silver": 28, "gold": 40},
    "national":        {"participation": 25, "bronze": 40, "silver": 55, "gold": 70},
    "international":   {"participation": 40, "bronze": 60, "silver": 80, "gold": 100},
}
# Fixed-point items in technical and leadership areas.
FIXED = {
    "technical": [
        ("hackathon", "Hackathon or design contest", COMPETITION),
        ("paper_conf", "Paper at a peer-reviewed conference", 30),
        ("paper_journal", "Journal paper", 45),
        ("patent", "Patent filed", 50),
        ("research_intern", "Research or industry internship completed", 25),
        ("club_project", "Club project shipped (tech clubs)", 10),
        ("open_source", "Merged open-source contribution (max 4 a year)", 5),
    ],
    "leadership": [
        ("secretary", "Club or society secretary / coordinator", 25),
        ("fest_core", "Fest core team member", 20),
        ("class_rep", "Class representative", 15),
        ("nss_ncc", "NSS / NCC – 100 service hours", 20),
        ("mentor", "Student mentor for first-years", 10),
        ("captain", "Team captain (any sport)", 10),
    ],
}


def points_for(category: str, kind: str, level: str, result: str) -> int:
    if category in ("sports", "cultural") or kind == "hackathon":
        return COMPETITION.get(level, COMPETITION["institute"]).get(result, 0)
    for k, _, pts in FIXED.get(category, []):
        if k == kind and isinstance(pts, int):
            return pts
    return 0


def rules() -> dict:
    return {
        "weights": [{"area": a, "label": AREA_LABEL[a], "weight": w} for a, w in WEIGHTS.items()],
        "academic": [
            {"item": "CGPA", "detail": "CGPA ÷ 10 × 70 (a CGPA of 8.0 gives 56 of 70)", "max": 70},
            {"item": "Attendance this term", "detail": "Average attendance across current courses; 75% gives 0, 100% gives 20", "max": 20},
            {"item": "Steady study", "detail": "Learning-activity XP in the last 60 days; 1,500 XP gives the full 10", "max": 10},
        ],
        "competition": [{"level": LEVELS[l], **{RESULTS[r]: p for r, p in v.items()}} for l, v in COMPETITION.items()],
        "technical": [{"item": label, "points": "by level and result (table above)" if not isinstance(p, int) else p} for _, label, p in FIXED["technical"]],
        "leadership": [{"item": label, "points": p} for _, label, p in FIXED["leadership"]],
        "notes": [
            "Each non-academic area is capped at 100 points per academic year.",
            "Only activities verified by the Student Affairs office count. Submit proof (certificate or result link) on the Progress page.",
            "Campus score = Σ (area score × weight) ÷ 10, so it runs from 0 to 1000.",
            "Department rankings use academics only; sports, cultural, technical and leadership rankings are institute-wide.",
        ],
    }


RANKS = [(0, "Novice", "newbie"), (220, "Apprentice", "pupil"), (320, "Practitioner", "specialist"),
         (420, "Expert", "expert"), (520, "Master", "cm"), (620, "Grandmaster", "gm")]


def rank_for(score: float) -> dict:
    cur = RANKS[0]
    for r in RANKS:
        if score >= r[0]:
            cur = r
    i = RANKS.index(cur)
    nxt = RANKS[i + 1] if i + 1 < len(RANKS) else None
    return {"name": cur[1], "tier": cur[2], "floor": cur[0], "next": nxt[1] if nxt else None, "next_at": nxt[0] if nxt else None}


def _year_start(today: date) -> date:
    return date(today.year if today.month >= 7 else today.year - 1, 7, 1)


def compute(db: Session, today: date, student_ids: list[int] | None = None) -> dict[int, dict]:
    """Scores for many students in a few queries."""
    q = select(Student.id, Student.user_id)
    if student_ids is not None:
        q = q.where(Student.id.in_(student_ids))
    pairs = db.execute(q).all()
    ids = [s for s, _ in pairs]
    if not ids:
        return {}
    cg = A.cgpa_map(db, ids)
    term = db.scalar(select(Term).where(Term.is_current.is_(True)))
    # attendance: share of sessions present or late, across current offerings
    att = defaultdict(lambda: [0, 0])
    if term:
        rows = db.execute(select(AttendanceRecord.student_id, AttendanceRecord.status, func.count())
                          .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
                          .join(Offering, Offering.id == AttendanceSession.offering_id)
                          .where(Offering.term_id == term.id, AttendanceRecord.student_id.in_(ids))
                          .group_by(AttendanceRecord.student_id, AttendanceRecord.status)).all()
        for sid, status, n in rows:
            if status == "excused":
                continue
            att[sid][1] += n
            if status in ("present", "late"):
                att[sid][0] += n
    uid_of = dict(pairs)
    xp = dict(db.execute(select(ActivityLog.user_id, func.sum(ActivityLog.xp))
                         .where(ActivityLog.occurred_on >= today - timedelta(days=60), ActivityLog.user_id.in_(uid_of.values()))
                         .group_by(ActivityLog.user_id)).all())
    pts = defaultdict(lambda: defaultdict(int))
    for sid, cat, p in db.execute(select(CampusActivity.student_id, CampusActivity.category, func.sum(CampusActivity.points))
                                  .where(CampusActivity.status == "verified", CampusActivity.occurred_on >= _year_start(today),
                                         CampusActivity.student_id.in_(ids))
                                  .group_by(CampusActivity.student_id, CampusActivity.category)).all():
        pts[sid][cat] = int(p or 0)
    out = {}
    for sid in ids:
        c = cg.get(sid) or 0.0
        a_pct = 100 * att[sid][0] / att[sid][1] if att[sid][1] else 0.0
        parts = {"cgpa": round(c / 10 * 70, 1), "attendance": round(max(0.0, min(1.0, (a_pct - 75) / 25)) * 20, 1),
                 "study": round(min(1.0, (xp.get(uid_of[sid]) or 0) / 1500) * 10, 1)}
        areas = {"academic": round(sum(parts.values()), 1)}
        for cat in ("technical", "sports", "cultural", "leadership"):
            areas[cat] = float(min(CAP, pts[sid][cat]))
        total = round(sum(areas[a] * WEIGHTS[a] for a in WEIGHTS) / 10)
        out[sid] = {"score": total, "areas": areas, "academic_parts": parts, "attendance_pct": round(a_pct, 1),
                    "rank": rank_for(total)}
    return out


def leaderboard(db: Session, today: date, area: str, department_id: int | None = None, batch_year: int | None = None,
                limit: int = 50, me: int | None = None) -> dict:
    q = select(Student).join(User, User.id == Student.user_id)
    if department_id:
        q = q.where(Student.department_id == department_id)
    studs = list(db.scalars(q))
    if batch_year:
        studs = [s for s in studs if s.batch.admission_year == batch_year]
    sc = compute(db, today, [s.id for s in studs])
    key = (lambda s: sc[s.id]["score"]) if area == "overall" else (lambda s: sc[s.id]["areas"][area])
    ordered = sorted(studs, key=lambda s: (-key(s), s.user.name))
    rows = [{"position": i + 1, "student_id": s.id, "name": s.user.name, "department": s.department.code,
             "batch": s.batch.admission_year, "value": key(s), "score": sc[s.id]["score"], "rank": sc[s.id]["rank"]["name"],
             "tier": sc[s.id]["rank"]["tier"]} for i, s in enumerate(ordered)]
    mine = next((r for r in rows if r["student_id"] == me), None)
    return {"rows": rows[:limit], "me": mine, "total": len(rows)}
