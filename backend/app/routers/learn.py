"""Student course pages, study materials, question-level analysis, the study chat and the campus score."""
from __future__ import annotations

import hashlib
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope, require_role
from ..config import settings
from ..db import get_db
from ..models import (
    Assessment, AssessmentQuestion, AssessmentScore, AttendanceRecord, AttendanceSession, CampusActivity, ChatMessage, ChatThread,
    Course, CourseMaterial, Enrollment, Faculty, LearningPath, Offering, Student, TeachingAssignment, Term, User,
)
from ..services import academics as A
from ..services import campus_score as CS
from ..services import gamification as GM
from ..services import study as ST
from ..services.audit import activity
from ..services.students import class_means, forecast

router = APIRouter(prefix="/api/student", tags=["student-learning"])
stu = require_role("student")
TODAY = date(2026, 12, 12) if settings.demo_mode else None


def _today() -> date:
    return TODAY or date.today()


def _me(db: Session, scope: Scope) -> Student:
    return db.get(Student, scope.principal.pid)


def _course(db: Session, code: str) -> Course:
    c = db.scalar(select(Course).where(Course.code == code.upper()))
    if c is None:
        raise HTTPException(404, f"No course with code {code.upper()} exists in the catalogue. Codes look like CHL501 or COL301.")
    return c


def _my_offering_for(db: Session, scope: Scope, course: Course) -> Offering | None:
    if not scope.offering_ids:
        return None
    return db.scalar(select(Offering).join(Term, Term.id == Offering.term_id)
                     .where(Offering.course_id == course.id, Offering.id.in_(scope.offering_ids)).order_by(Term.code.desc()))


def _instructors(db: Session, offering_id: int) -> list[dict]:
    rows = db.execute(select(User.name, Faculty.designation, Faculty.lab).join(Faculty, Faculty.user_id == User.id)
                      .join(TeachingAssignment, TeachingAssignment.faculty_id == Faculty.id)
                      .where(TeachingAssignment.offering_id == offering_id)).all()
    return [{"name": n, "designation": d, "lab": l} for n, d, l in rows]


def _catalog(db: Session, c: Course) -> dict:
    pre = [{"code": p.code, "title": p.title} for p in db.scalars(select(Course).where(Course.code.in_(c.prerequisites_json or ["-"])))]
    term = A.current_term(db)
    cur = db.scalar(select(Offering).where(Offering.course_id == c.id, Offering.term_id == term.id))
    return {"code": c.code, "title": c.title, "department": c.department.name, "department_code": c.department.code,
            "credits": c.credits, "ltp": c.ltp, "category": c.category, "semester_level": c.semester_level, "is_lab": c.is_lab,
            "description": c.description, "topics": c.topics_json, "skills": c.skills_json, "prerequisites": pre,
            "offered_to": f"B.Tech {c.department.name}, semester {c.semester_level}",
            "usually_offered": "Odd semester (July–December)" if c.semester_level % 2 else "Even semester (January–May)",
            "this_term": {"term": term.code, "section": cur.section, "instructors": _instructors(db, cur.id),
                          "enrolled": db.scalar(select(func.count()).select_from(Enrollment).where(Enrollment.offering_id == cur.id))}
            if cur else None}


def _materials(db: Session, c: Course) -> list[dict]:
    rows = db.scalars(select(CourseMaterial).where(CourseMaterial.course_id == c.id)
                      .order_by(CourseMaterial.week.is_(None), CourseMaterial.week, CourseMaterial.id))
    return [{"id": m.id, "kind": m.kind, "title": m.title, "description": m.description, "week": m.week, "filename": m.filename,
             "words": len(m.text.split()), "added": m.created_at.date().isoformat() if m.created_at else None} for m in rows]


@router.get("/courses/{code}")
def course_page(code: str, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    c = _course(db, code)
    s = _me(db, scope)
    o = _my_offering_for(db, scope, c)
    out = {"catalog": _catalog(db, c), "registered": o is not None}
    if o is None:
        return out
    term = o.term
    att = A.attendance_map(db, o.id)
    mine = att.get(s.id, {})
    pcts = [v["pct"] for v in att.values() if v["pct"] is not None]
    sessions = db.execute(select(AttendanceSession.session_date, AttendanceRecord.status)
                          .join(AttendanceRecord, (AttendanceRecord.session_id == AttendanceSession.id) & (AttendanceRecord.student_id == s.id), isouter=True)
                          .where(AttendanceSession.offering_id == o.id).order_by(AttendanceSession.session_date)).all()
    m = A.score_matrix(db, o.id)
    my = m.get(s.id, {})
    asm = []
    for a in db.scalars(select(Assessment).where(Assessment.offering_id == o.id).order_by(Assessment.held_on.is_(None), Assessment.held_on, Assessment.id)):
        vals = [v[a.id][0] for v in m.values() if a.id in v and v[a.id][0] is not None]
        has_q = db.scalar(select(func.count()).select_from(AssessmentQuestion).where(AssessmentQuestion.assessment_id == a.id)) > 0
        asm.append({"id": a.id, "name": a.name, "type": a.type, "max_marks": a.max_marks, "weight_pct": a.weight_pct,
                    "held_on": a.held_on.isoformat() if a.held_on else None, "score": my.get(a.id, (None, False))[0],
                    "excused": my.get(a.id, (None, False))[1], "class_avg": round(sum(vals) / len(vals), 1) if vals else None,
                    "class_max": max(vals) if vals else None, "analysis": has_q and my.get(a.id, (None, False))[0] is not None})
    fg = A.published_grade(db, o.id, s.id)
    live = None
    for sess in db.scalars(select(AttendanceSession).where(AttendanceSession.offering_id == o.id, AttendanceSession.qr_code.is_not(None))):
        from datetime import datetime
        _, exp = sess.qr_code.split("|")
        if datetime.fromisoformat(exp) > datetime.now():
            live = {"expires_at": exp}
    out.update({
        "offering": {**A.offering_label(o), "term": term.code, "current": term.is_current, "instructors": _instructors(db, o.id)},
        "attendance": {**mine, "class_avg": round(sum(pcts) / len(pcts), 1) if pcts else None,
                       "sessions": [{"date": d.isoformat(), "status": st or "absent"} for d, st in sessions]},
        "assessments": asm, "total_so_far": A.totals_for_offering(db, o.id, [s.id]).get(s.id),
        "grade": {"label": fg.grade_label, "point": fg.grade_point, "total_pct": fg.total_pct} if fg else None,
        "forecast": forecast(db, s, o, class_means(db, o)) if term.is_current and not fg else None,
        "materials": _materials(db, c), "live_attendance": live,
    })
    return out


@router.get("/courses/{code}/materials/{mid}")
def material(code: str, mid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    c = _course(db, code)
    if _my_offering_for(db, scope, c) is None:
        raise NOT_FOUND
    m = db.get(CourseMaterial, mid)
    if m is None or m.course_id != c.id:
        raise NOT_FOUND
    activity(db, scope.principal.user_id, "lesson", 2)
    db.commit()
    return {"id": m.id, "kind": m.kind, "title": m.title, "description": m.description, "week": m.week, "text": m.text,
            "filename": m.filename}


# ------------------------------------------------------------------ question-level analysis
def split_marks(total: float, maxes: list[float], key: str) -> list[float]:
    """Spread a recorded total across questions in a stable way (question-wise entry is optional for instructors)."""
    if total is None:
        return [None] * len(maxes)
    mx = sum(maxes)
    f = total / mx if mx else 0
    h = hashlib.sha256(key.encode()).digest()
    raw = [min(1.0, max(0.0, f + (h[i] / 255 - 0.5) * 0.5)) for i in range(len(maxes))]
    for _ in range(30):  # rescale towards the exact total, respecting each question's maximum
        cur = sum(r * m for r, m in zip(raw, maxes))
        if abs(cur - total) < 1e-6 or cur == 0:
            break
        k = total / cur
        raw = [min(1.0, r * k) for r in raw]
        if all(r >= 1.0 for r in raw):
            break
    vals = [round(r * m * 2) / 2 for r, m in zip(raw, maxes)]  # half marks, like a real script
    vals[-1] = round(max(0.0, min(maxes[-1], total - sum(vals[:-1]))), 1)
    return vals


@router.get("/assessments/{aid}")
def assessment_analysis(aid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    a = db.get(Assessment, aid)
    if a is None or a.offering_id not in scope.offering_ids:
        raise NOT_FOUND
    s = _me(db, scope)
    sc = db.scalar(select(AssessmentScore).where(AssessmentScore.assessment_id == a.id, AssessmentScore.student_id == s.id))
    qs = list(db.scalars(select(AssessmentQuestion).where(AssessmentQuestion.assessment_id == a.id).order_by(AssessmentQuestion.qno)))
    if not qs or sc is None or sc.score is None:
        raise HTTPException(404, "Question-wise analysis is not available for this assessment yet.")
    maxes = [q.max_marks for q in qs]
    mine = split_marks(sc.score, maxes, f"{s.id}:{a.id}")
    others = db.execute(select(AssessmentScore.student_id, AssessmentScore.score).where(AssessmentScore.assessment_id == a.id,
                                                                                         AssessmentScore.score.is_not(None))).all()
    class_q = [0.0] * len(qs)
    for sid, total in others:
        for i, v in enumerate(split_marks(total, maxes, f"{sid}:{a.id}")):
            class_q[i] += v
    n = max(1, len(others))
    o = db.get(Offering, a.offering_id)
    items = []
    for q, got, cs in zip(qs, mine, class_q):
        lost = round(q.max_marks - got, 1)
        items.append({"qno": q.qno, "text": q.text, "topic": q.topic, "max_marks": q.max_marks, "scored": got, "class_avg": round(cs / n, 1),
                      "status": "full" if lost <= 0 else "partial" if got > 0 else "missed",
                      "model_answer": q.model_answer, "common_mistake": q.common_mistake if lost > 0 else ""})
    weakest = sorted([i for i in items if i["status"] != "full"], key=lambda i: i["scored"] / i["max_marks"])[:2]
    return {"assessment": {"id": a.id, "name": a.name, "type": a.type, "max_marks": a.max_marks, "weight_pct": a.weight_pct,
                           "held_on": a.held_on.isoformat() if a.held_on else None, "score": sc.score,
                           "class_avg": round(sum(t for _, t in others) / n, 1)},
            "course": {"code": o.course.code, "title": o.course.title}, "questions": items,
            "revise": [{"topic": w["topic"], "qno": w["qno"]} for w in weakest],
            "note": "Your instructor recorded the total for this paper; marks per question are estimated from that total and the paper's marking scheme."}


# ------------------------------------------------------------------ study chat
class ThreadIn(BaseModel):
    scope: str = Field(pattern="^(course|path)$")
    ref: str = Field(min_length=1, max_length=40)


class MessageIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    web: bool = True


def _check_ref(db: Session, scope: Scope, s: Student, kind: str, ref: str) -> tuple[Course | None, str]:
    if kind == "course":
        c = _course(db, ref)
        if _my_offering_for(db, scope, c) is None:
            raise HTTPException(403, "The study chat is available for courses you are registered in.")
        return c, f"{c.code} {c.title}"
    p = db.get(LearningPath, int(ref)) if ref.isdigit() else None
    if p is None or p.student_id != s.id:
        raise NOT_FOUND
    c = db.get(Offering, p.target_offering_id).course if p.target_offering_id else None
    return c, p.goal


def _thread(db: Session, s: Student, tid: int) -> ChatThread:
    t = db.get(ChatThread, tid)
    if t is None or t.student_id != s.id:
        raise NOT_FOUND
    return t


def _msg(m: ChatMessage) -> dict:
    return {"id": m.id, "role": m.role, "text": m.text, "sources": m.sources_json, "ai": m.ai_json.get("ai") if m.ai_json else None,
            "followups": (m.ai_json or {}).get("followups", []), "mode": (m.ai_json or {}).get("mode"),
            "search_entry": (m.ai_json or {}).get("search_entry", ""), "at": m.created_at.isoformat() if m.created_at else None}


@router.get("/study/threads")
def threads(scope_kind: str, ref: str, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    _check_ref(db, scope, s, scope_kind, ref)
    rows = db.scalars(select(ChatThread).where(ChatThread.student_id == s.id, ChatThread.scope == scope_kind,
                                               ChatThread.scope_ref == ref.upper() if scope_kind == "course" else ChatThread.scope_ref == ref)
                      .order_by(ChatThread.updated_at.desc(), ChatThread.id.desc()))
    return {"threads": [{"id": t.id, "title": t.title, "updated_at": t.updated_at.isoformat() if t.updated_at else None} for t in rows]}


@router.post("/study/threads")
def new_thread(body: ThreadIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    _check_ref(db, scope, s, body.scope, body.ref)
    t = ChatThread(student_id=s.id, scope=body.scope, scope_ref=body.ref.upper() if body.scope == "course" else body.ref)
    db.add(t)
    db.commit()
    return {"id": t.id, "title": t.title, "messages": []}


@router.get("/study/threads/{tid}")
def get_thread(tid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    t = _thread(db, s, tid)
    msgs = db.scalars(select(ChatMessage).where(ChatMessage.thread_id == t.id).order_by(ChatMessage.id))
    return {"id": t.id, "title": t.title, "messages": [_msg(m) for m in msgs]}


@router.delete("/study/threads/{tid}")
def delete_thread(tid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    t = _thread(db, s, tid)
    for m in db.scalars(select(ChatMessage).where(ChatMessage.thread_id == t.id)):
        db.delete(m)
    db.delete(t)
    db.commit()
    return {"ok": True}


@router.post("/study/threads/{tid}/messages")
def send(tid: int, body: MessageIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    t = _thread(db, s, tid)
    course, topic = _check_ref(db, scope, s, t.scope, t.scope_ref)
    res = ST.answer(db, t, body.text, course, topic, body.web)
    um = ChatMessage(thread_id=t.id, role="user", text=body.text)
    bm = ChatMessage(thread_id=t.id, role="assistant", text=res["text"], sources_json=res["sources"],
                     ai_json={"ai": res["ai"], "followups": res.get("followups", []), "mode": res["mode"], "search_entry": res.get("search_entry", "")})
    db.add_all([um, bm])
    ST.touch(t, body.text)
    activity(db, scope.principal.user_id, "lesson", 3)
    db.commit()
    return {"thread": {"id": t.id, "title": t.title}, "user": _msg(um), "reply": _msg(bm)}


# ------------------------------------------------------------------ campus score
@router.get("/progress")
def progress(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    today = _today()
    mine = CS.compute(db, today, [s.id])[s.id]
    g = GM.profile(db, s.user_id, today)
    acts = db.scalars(select(CampusActivity).where(CampusActivity.student_id == s.id).order_by(CampusActivity.occurred_on.desc()))
    positions = {}
    for area, dept in (("overall", None), ("academic", s.department_id)):
        lb = CS.leaderboard(db, today, area, department_id=dept, me=s.id, limit=0)
        positions[area] = {"position": lb["me"]["position"] if lb["me"] else None, "of": lb["total"]}
    return {"me": {**mine, "student_id": s.id, "name": s.user.name, "department": s.department.code, "batch": s.batch.admission_year},
            "streak": g["streak"], "xp_total": g["xp_total"], "heatmap": g["heatmap"], "badges": g["badges"], "positions": positions,
            "activities": [{"id": a.id, "category": a.category, "title": a.title, "level": CS.LEVELS.get(a.level, a.level),
                            "result": CS.RESULTS.get(a.result, a.result), "points": a.points, "date": a.occurred_on.isoformat(),
                            "status": a.status} for a in acts],
            "rules": CS.rules(), "ranks": [{"name": n, "from": r, "tier": t} for r, n, t in CS.RANKS],
            "departments": [{"id": d.id, "code": d.code} for d in sorted({x.department for x in db.scalars(select(Student))}, key=lambda d: d.code)],
            "my_department_id": s.department_id}


@router.get("/leaderboard")
def leaderboard(area: str = "overall", department_id: int | None = None, batch: int | None = None,
                scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    if area not in ("overall", *CS.WEIGHTS):
        raise HTTPException(400, "Unknown area")
    if area != "academic":
        department_id = None  # non-academic rankings are institute-wide by design
    s = _me(db, scope)
    return CS.leaderboard(db, _today(), area, department_id=department_id, batch_year=batch, me=s.id, limit=20)


class ActivityIn(BaseModel):
    category: str = Field(pattern="^(sports|cultural|technical|leadership)$")
    kind: str = Field(max_length=30, default="")
    title: str = Field(min_length=3, max_length=160)
    level: str = Field(pattern="^(institute|inter_institute|national|international)$")
    result: str = Field(pattern="^(participation|bronze|silver|gold)$")
    occurred_on: date
    evidence: str = Field(min_length=5, max_length=300)


@router.post("/activities")
def claim_activity(body: ActivityIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    if body.occurred_on > _today():
        raise HTTPException(400, "The date can't be in the future")
    pts = CS.points_for(body.category, body.kind, body.level, body.result)
    a = CampusActivity(student_id=s.id, category=body.category, title=body.title, level=body.level, result=body.result, points=pts,
                       occurred_on=body.occurred_on, status="pending", evidence=body.evidence)
    db.add(a)
    db.commit()
    return {"id": a.id, "points": pts, "status": "pending"}


# ------------------------------------------------------------------ voice answers (interview prep)
from fastapi import File, UploadFile  # noqa: E402

from ..services import voice as VO  # noqa: E402


@router.get("/voice")
def voice_status(scope: Scope = Depends(stu)) -> dict:
    return {"server": VO.available()}


@router.post("/voice/transcribe")
async def voice_transcribe(file: UploadFile = File(...), scope: Scope = Depends(stu)) -> dict:
    data = await file.read()
    return {"text": VO.transcribe(data, file.filename or "answer.webm", file.content_type or "audio/webm")}
