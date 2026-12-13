"""Student portal: everything is scoped to the signed-in student (BLUEPRINT §6, §10)."""
from __future__ import annotations

from datetime import date, datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope, require_role
from ..config import settings
from ..db import get_db
from ..models import (Application, AttendanceRecord, AttendanceSession, Course, FeeInvoice, FeePayment, FeeWaiver, FeedbackSubmission,
                      FinalGrade, Interview, LearningPath, Offering, Opportunity, Prediction, QuizAttempt, Resume, Student, Term)
from ..services import academics as A
from ..services import career as CA
from ..services import feedback as FB
from ..services import fees as FE
from ..services import gamification as GM
from ..services import interview as IV
from ..services import learning as LE
from ..services import opportunities as OP
from ..services import resume as RS
from ..services.audit import activity, audit
from ..services.skills import taxonomy
from ..services.students import class_means, current_offerings, forecast, skill_vector, student_context
from ..services.fmt import inr

router = APIRouter(prefix="/api/student", tags=["student"])
stu = require_role("student")


def _me(db: Session, scope: Scope) -> Student:
    return db.get(Student, scope.principal.pid)


def _my_offering(db: Session, scope: Scope, oid: int) -> Offering:
    if oid not in scope.offering_ids:
        raise NOT_FOUND
    return db.get(Offering, oid)


# ------------------------------------------------------------------ home & academics
@router.get("/home")
def home(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    ctx = student_context(db, s)
    inv = db.scalar(select(FeeInvoice).where(FeeInvoice.student_id == s.id).order_by(FeeInvoice.id.desc()))
    top = [o for o in OP.list_for_student(db, s, None) if o["match"]["eligible"] and not o["application_status"]][:3]
    g = GM.profile(db, s.user_id)
    g.pop("heatmap")
    from datetime import date as _d
    from ..services import campus_score as CS
    cs = CS.compute(db, _d(2026, 12, 12) if settings.demo_mode else _d.today(), [s.id])[s.id]
    g["campus"] = {"score": cs["score"], "rank": cs["rank"]}
    alerts = []
    for c in ctx["courses"]:
        if c["band"] in ("at_risk", "watch") and not c["grade"]:
            alerts.append({"kind": "course", "text": f"{c['code']} forecast {c['predicted_pct']}% ({c['band'].replace('_', ' ')})",
                           "href": f"/student/courses/{c['code']}"})
        if c["attendance_pct"] is not None and c["attendance_pct"] < 75:
            alerts.append({"kind": "attendance", "text": f"{c['code']} attendance {c['attendance_pct']}% is below 75%",
                           "href": f"/student/courses/{c['code']}#attendance"})
    if inv and inv.status in ("overdue", "pending", "partially_waived") and FE.balance(inv) > 0:
        alerts.append({"kind": "fees", "text": f"Fee balance {inr(FE.balance(inv))} ({inv.status.replace('_', ' ')}), due {inv.due_date:%d %b}",
                       "href": "/student/fees"})
    return {"profile": {k: ctx[k] for k in ("name", "department", "batch", "semester", "cgpa", "career_goal", "prep_level")},
            "roll_no": s.roll_no, "courses": ctx["courses"], "alerts": alerts, "opportunities": top,
            "fees": FE.invoice_dict(inv) if inv else None, "gamification": g, "applications": ctx["applications"]}


@router.get("/academics")
def academics(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    current = []
    for o in current_offerings(db, s.id):
        att = A.attendance_map(db, o.id).get(s.id, {})
        m = A.score_matrix(db, o.id).get(s.id, {})
        from ..models import Assessment
        asm = [{"id": a.id, "name": a.name, "max_marks": a.max_marks, "weight_pct": a.weight_pct, "held_on": a.held_on.isoformat() if a.held_on else None,
                "score": m.get(a.id, (None, False))[0], "excused": m.get(a.id, (None, False))[1]}
               for a in db.scalars(select(Assessment).where(Assessment.offering_id == o.id).order_by(Assessment.id))]
        fg = A.published_grade(db, o.id, s.id)
        current.append({**A.offering_label(o), "attendance": att, "assessments": asm,
                        "total_so_far": A.totals_for_offering(db, o.id, [s.id]).get(s.id),
                        "grade": {"label": fg.grade_label, "point": fg.grade_point, "total_pct": fg.total_pct} if fg else None,
                        "forecast": forecast(db, s, o, class_means(db, o))})
    hist = db.execute(select(Term.code, Course.code, Course.title, Course.credits, FinalGrade.grade_label, FinalGrade.grade_point, FinalGrade.total_pct)
                      .select_from(FinalGrade).join(Offering, Offering.id == FinalGrade.offering_id).join(Course, Course.id == Offering.course_id)
                      .join(Term, Term.id == Offering.term_id).where(FinalGrade.student_id == s.id, Term.is_current.is_(False))
                      .order_by(Term.code, Course.code)).all()
    return {"cgpa": A.cgpa(db, s.id), "sgpa": A.sgpa_by_term(db, s.id), "current": current,
            "history": [{"term": t, "code": c, "title": ti, "credits": cr, "grade": gl, "grade_point": gp, "total_pct": tp}
                        for t, c, ti, cr, gl, gp, tp in hist]}


class PrepIn(BaseModel):
    prep_level: int = Field(ge=1, le=5)


@router.post("/courses/{oid}/forecast")
def course_forecast(oid: int, body: PrepIn | None = None, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    """What-if: the student can set their self-reported preparation level and see the forecast update."""
    s = _me(db, scope)
    o = _my_offering(db, scope, oid)
    if body:
        s.prep_level = body.prep_level
    f = forecast(db, s, o, class_means(db, o))
    if f is None:
        raise HTTPException(503, "Forecast model is not trained yet")
    db.add(Prediction(student_id=s.id, offering_id=o.id, model_version=f["model_version"], predicted_pct=f["predicted_pct"],
                      band=f["band"], factors_json=f["factors"], prep_level=s.prep_level))
    db.commit()
    return {"course": A.offering_label(o), **f}


@router.post("/attendance/checkin")
def checkin(body: dict, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    code = str(body.get("code", "")).strip()
    if not (len(code) == 6 and code.isdigit()):
        raise HTTPException(400, "Enter the 6-digit code shown by your professor")
    now = datetime.now()
    for sess in db.scalars(select(AttendanceSession).where(AttendanceSession.qr_code.is_not(None),
                                                           AttendanceSession.offering_id.in_(scope.offering_ids or {-1}))):
        c, exp = sess.qr_code.split("|")
        if c == code:
            if datetime.fromisoformat(exp) < now:
                raise HTTPException(410, "This code has expired. Ask your professor to show a new one.")
            if db.scalar(select(AttendanceRecord.id).where(AttendanceRecord.session_id == sess.id, AttendanceRecord.student_id == scope.principal.pid)):
                return {"ok": True, "already": True, "course": db.get(Offering, sess.offering_id).course.code}
            db.add(AttendanceRecord(session_id=sess.id, student_id=scope.principal.pid, status="present"))
            activity(db, scope.principal.user_id, "attendance", 2)
            db.commit()
            return {"ok": True, "already": False, "course": db.get(Offering, sess.offering_id).course.code}
    raise HTTPException(404, "Code not recognised for your courses")


# ------------------------------------------------------------------ profile
class ProfileIn(BaseModel):
    interests: list[str] | None = Field(None, max_length=12)
    skills: list[str] | None = Field(None, max_length=40)
    career_goal: str | None = Field(None, max_length=120)
    prep_level: int | None = Field(None, ge=1, le=5)


@router.get("/profile")
def get_profile(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    return {**A.student_label(s, A.cgpa(db, s.id)), "email": s.user.email, "interests": s.interests_json, "skills": s.skills_json,
            "career_goal": s.career_goal, "prep_level": s.prep_level,
            "profile_updated_at": s.profile_updated_at.isoformat() if s.profile_updated_at else None,
            "derived_skills": sorted(skill_vector(db, s).items(), key=lambda kv: -kv[1])[:30],
            "role_options": [{"id": r["id"], "title": r["title"]} for r in taxonomy()["roles"]]}


@router.patch("/profile")
def patch_profile(body: ProfileIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    if body.interests is not None:
        s.interests_json = [i.strip()[:40] for i in body.interests if i.strip()]
    if body.skills is not None:
        s.skills_json = sorted({i.strip()[:40] for i in body.skills if i.strip()}, key=str.lower)
    if body.career_goal is not None:
        s.career_goal = body.career_goal.strip() or None
    if body.prep_level is not None:
        s.prep_level = body.prep_level
    s.profile_updated_at = datetime.now()
    audit(db, scope, "profile.update", "student", s.id)
    db.commit()
    return get_profile(scope, db)


# ------------------------------------------------------------------ resume
def _resume_dict(r: Resume) -> dict:
    return {"resume_id": r.id, "filename": r.filename, "ats_score": r.ats_score, "skills": r.skills_json, "analysis": r.analysis_json,
            "created_at": r.created_at.isoformat() if r.created_at else None, "excerpt": r.text[:1500]}


@router.post("/resume")
async def upload_resume(file: UploadFile = File(...), target_role: str | None = Form(None), scope: Scope = Depends(stu),
                        db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    data = await file.read(RS.MAX_BYTES + 1)
    text = RS.extract_text(file.filename or "resume", data)
    a = RS.analyse(text, target_role)
    sug, meta = RS.suggestions(text, a)
    r = Resume(student_id=s.id, filename=(file.filename or "resume")[:120], text=text, parsed_json={"sections": a["sections_present"]},
               skills_json=a["skills"], ats_score=a["ats_score"], analysis_json={**a, "suggestions": sug, "ai": meta})
    db.add(r)
    activity(db, s.user_id, "resume", 15)
    db.commit()
    return _resume_dict(r)


class BuildIn(BaseModel):
    target_role: str | None = None
    phone: str | None = Field(None, max_length=20)
    link: str | None = Field(None, max_length=120)
    education: list[str] = Field(default_factory=list, max_length=6)
    experience: list[str] = Field(default_factory=list, max_length=10)
    projects: list[str] = Field(default_factory=list, max_length=10)
    skills: list[str] = Field(default_factory=list, max_length=40)
    achievements: list[str] = Field(default_factory=list, max_length=10)


@router.post("/resume/build")
def build_resume(body: BuildIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    skills = body.skills or s.skills_json
    text = RS.build_resume_text({"name": s.user.name, "email": s.user.email, "phone": body.phone, "link": body.link},
                                {"education": body.education or [f"B.Tech. {s.department.name}, CGPA {A.cgpa(db, s.id)}"],
                                 "experience": body.experience, "projects": body.projects, "skills": [", ".join(skills)],
                                 "achievements": body.achievements})
    a = RS.analyse(text, body.target_role)
    sug, meta = RS.suggestions(text, a)
    r = Resume(student_id=s.id, filename="built-with-campus-os.txt", text=text, parsed_json={"sections": a["sections_present"]},
               skills_json=a["skills"], ats_score=a["ats_score"], analysis_json={**a, "suggestions": sug, "ai": meta})
    db.add(r)
    activity(db, s.user_id, "resume", 15)
    db.commit()
    return {**_resume_dict(r), "text": text}


@router.get("/resumes")
def resumes(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Resume).where(Resume.student_id == scope.principal.pid).order_by(Resume.id.desc()).limit(10))
    return {"resumes": [_resume_dict(r) for r in rows]}


# ------------------------------------------------------------------ careers & learning
@router.get("/careers")
def careers(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    sk = skill_vector(db, s)
    return {"skills": sk, "goal": s.career_goal, "roles": CA.recommend(sk, s.career_goal, s.interests_json, limit=8)}


@router.post("/careers/narrative")
def careers_narrative(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    sk = skill_vector(db, s)
    top = CA.recommend(sk, s.career_goal, s.interests_json, limit=4)
    out, meta = CA.narrative(student_context(db, s), top)
    return {**out, "ai": meta}


class LongIn(BaseModel):
    role_id: str


class ShortIn(BaseModel):
    offering_id: int | None = None
    opportunity_id: int | None = None


def _save_path(db: Session, s: Student, horizon: str, goal: str, plan: dict, meta: dict, **kw) -> dict:
    lp = LearningPath(student_id=s.id, horizon=horizon, goal=goal, plan_json={**plan, "ai": meta}, degraded=meta["degraded"], **kw)
    db.add(lp)
    activity(db, s.user_id, "learning_plan", 10)
    db.commit()
    return {"path_id": lp.id, "goal": goal, **plan, "ai": meta}


@router.post("/learning/long")
def learning_long(body: LongIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    role = next((r for r in taxonomy()["roles"] if r["id"] == body.role_id), None)
    if role is None:
        raise HTTPException(404, "Unknown role")
    fit = CA.role_fit(skill_vector(db, s), role)
    plan, meta = LE.long_plan(student_context(db, s), fit)
    return _save_path(db, s, "long", role["title"], plan, meta)


@router.post("/learning/short")
def learning_short(body: ShortIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    if body.offering_id:
        o = _my_offering(db, scope, body.offering_id)
        f = forecast(db, s, o, class_means(db, o))
        weak = [x["label"] for x in (f["factors"] if f else []) if x["impact"] < 0]
        plan, meta = LE.short_plan_course({"title": o.course.title, "code": o.course.code, "topics": o.course.topics_json}, weak)
        return _save_path(db, s, "short", o.course.title, plan, meta, target_offering_id=o.id)
    if body.opportunity_id:
        opp = db.get(Opportunity, body.opportunity_id)
        if opp is None or opp.status != "open":
            raise NOT_FOUND
        m = OP.match_for(db, s, opp)
        plan, meta = LE.short_plan_opportunity({"title": opp.title, "organisation": opp.organisation}, m["missing_skills"])
        return _save_path(db, s, "short", opp.title, plan, meta, opportunity_id=opp.id)
    raise HTTPException(400, "Choose a course or an opportunity")


class CustomIn(BaseModel):
    goal_type: str = Field(pattern="^(course|track|topic)$")
    offering_id: int | None = None
    track: str | None = None
    topic: str | None = Field(None, max_length=120)
    subtopics: list[str] = Field(default_factory=list, max_length=12)
    days: int = Field(14, ge=3, le=120)
    hours_per_week: int = Field(8, ge=1, le=40)
    focus: list[str] = Field(default_factory=lambda: ["theory", "practice"], max_length=6)
    level: str = Field("intermediate", pattern="^(beginner|intermediate|advanced)$")
    notes: str = Field("", max_length=400)


@router.get("/learning/options")
def learning_options(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    courses = [{"offering_id": o.id, "code": o.course.code, "title": o.course.title, "topics": o.course.topics_json}
               for o in current_offerings(db, s.id)]
    return {"courses": courses, "tracks": [{"name": k, "topics": v} for k, v in LE.TRACKS.items()],
            "focus": [{"id": k, "label": {"theory": "Theory", "practice": "Practice problems", "pyq": "Previous-year questions",
                                          "quiz": "Quizzes", "projects": "Projects", "revision": "Quick revision sheets"}[k]} for k in LE.FOCUS_TASKS]}


@router.post("/learning/custom")
def learning_custom(body: CustomIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    target = None
    if body.goal_type == "course":
        if not body.offering_id:
            raise HTTPException(400, "Choose a course")
        o = _my_offering(db, scope, body.offering_id)
        goal, topics, target = f"{o.course.code} {o.course.title}", body.subtopics or o.course.topics_json, o.id
    elif body.goal_type == "track":
        if body.track not in LE.TRACKS:
            raise HTTPException(400, "Choose a track")
        goal, topics = body.track, body.subtopics or LE.TRACKS[body.track]
    else:
        if not body.topic or len(body.topic.strip()) < 2:
            raise HTTPException(400, "Write the topic you want to learn")
        goal = body.topic.strip()
        topics = body.subtopics or [f"{goal}: foundations", f"{goal}: core techniques", f"{goal}: applied problems", f"{goal}: review"]
    res_map = {t: LE.resources_for(t, 2) for t in topics}
    plan, meta = LE.custom_plan(goal, topics, body.days, body.hours_per_week, body.focus, body.level, body.notes, res_map)
    plan["settings"] = {"days": body.days, "hours_per_week": body.hours_per_week, "focus": body.focus, "level": body.level, "goal_type": body.goal_type}
    return _save_path(db, s, "short" if body.days <= 30 else "long", goal, plan, meta, target_offering_id=target)


@router.get("/learning/{path_id}")
def learning_one(path_id: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    lp = db.get(LearningPath, path_id)
    if lp is None or lp.student_id != scope.principal.pid:
        raise NOT_FOUND
    best = db.scalar(select(QuizAttempt.score_pct).where(QuizAttempt.path_id == lp.id).order_by(QuizAttempt.score_pct.desc()))
    course = db.get(Offering, lp.target_offering_id).course.code if lp.target_offering_id else None
    return {"path_id": lp.id, "horizon": lp.horizon, "goal": lp.goal, "created_at": lp.created_at.isoformat(), "best_quiz": best,
            "course_code": course, **lp.plan_json}


@router.delete("/learning/{path_id}")
def delete_path(path_id: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    lp = db.get(LearningPath, path_id)
    if lp is None or lp.student_id != scope.principal.pid:
        raise NOT_FOUND
    for qa in db.scalars(select(QuizAttempt).where(QuizAttempt.path_id == lp.id)):
        db.delete(qa)
    db.delete(lp)
    db.commit()
    return {"ok": True}


@router.get("/learning")
def learning(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(LearningPath).where(LearningPath.student_id == scope.principal.pid).order_by(LearningPath.id.desc()).limit(12))
    out = []
    for lp in rows:
        best = db.scalar(select(QuizAttempt.score_pct).where(QuizAttempt.path_id == lp.id).order_by(QuizAttempt.score_pct.desc()))
        out.append({"path_id": lp.id, "horizon": lp.horizon, "goal": lp.goal, "created_at": lp.created_at.isoformat(),
                    "best_quiz": best, **lp.plan_json})
    return {"paths": out}


class QuizIn(BaseModel):
    answers: list[int]


@router.post("/learning/{path_id}/quiz")
def quiz(path_id: int, body: QuizIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    lp = db.get(LearningPath, path_id)
    if lp is None or lp.student_id != scope.principal.pid:
        raise NOT_FOUND
    qs = lp.plan_json.get("quiz") or []
    if not qs:
        raise HTTPException(400, "This plan has no quiz")
    correct = sum(1 for q, a in zip(qs, body.answers) if q["answer_index"] == a)
    pct = round(100 * correct / len(qs), 1)
    db.add(QuizAttempt(student_id=lp.student_id, path_id=lp.id, score_pct=pct))
    s = _me(db, scope)
    activity(db, s.user_id, "quiz", 5 + correct * 4)
    new_rating = GM.update_rating(db, s.user_id, pct / 100, difficulty=1350)
    db.commit()
    return {"score_pct": pct, "correct": correct, "total": len(qs), "rating": new_rating,
            "review": [{"question": q["question"], "your_answer": a, "answer_index": q["answer_index"], "explanation": q.get("explanation", "")}
                       for q, a in zip(qs, body.answers)]}


# ------------------------------------------------------------------ interview
class StartIn(BaseModel):
    role_id: str | None = None
    opportunity_id: int | None = None
    resume_id: int | None = None


@router.post("/interview/start")
def interview_start(body: StartIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    role_title, role_id = None, body.role_id
    if body.opportunity_id:
        opp = db.get(Opportunity, body.opportunity_id)
        if opp is None:
            raise NOT_FOUND
        role_title = opp.title
    role = next((r for r in taxonomy()["roles"] if r["id"] == role_id), None)
    role_title = role_title or (role["title"] if role else "General")
    iv = Interview(student_id=s.id, opportunity_id=body.opportunity_id, role=role_title, mode="text", transcript_json=[],
                   rubric_json={}, status="in_progress")
    db.add(iv)
    db.flush()
    qs, meta = IV.questions(role_id, role_title, student_context(db, s), seed=iv.id)
    if body.resume_id:
        res = db.get(Resume, body.resume_id)
        if res is None or res.student_id != s.id:
            raise NOT_FOUND
        rq, _ = IV.resume_questions(res.text, role_title, 2)
        qs = qs[:1] + rq + qs[1:4]  # one role question first, then the resume, then the rest
        qs = qs[:5]
    iv.transcript_json = [{"question": q["question"], "signals": q["signals"], "follow_ups": q["follow_ups"], "answer": None}
                          for q in qs]
    db.commit()
    return {"interview_id": iv.id, "role": role_title, "total": len(qs), "index": 0, "question": qs[0]["question"], "ai": meta}


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=4000)


@router.post("/interview/{iid}/answer")
def interview_answer(iid: int, body: AnswerIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    iv = db.get(Interview, iid)
    if iv is None or iv.student_id != scope.principal.pid:
        raise NOT_FOUND
    if iv.status != "in_progress":
        raise HTTPException(400, "This interview is finished")
    tr = [dict(t) for t in iv.transcript_json]
    idx = next((i for i, t in enumerate(tr) if t["answer"] is None), None)
    if idx is None:
        raise HTTPException(400, "All questions are answered; finish the interview")
    tr[idx]["answer"] = body.answer.strip()
    fu, meta = IV.follow_up(tr[idx], body.answer)
    tr[idx]["feedback"] = fu
    iv.transcript_json = tr
    db.commit()
    nxt = idx + 1 if idx + 1 < len(tr) else None
    return {"index": idx, "acknowledgement": fu["acknowledgement"], "follow_up": fu["follow_up"],
            "next_index": nxt, "next_question": tr[nxt]["question"] if nxt is not None else None, "ai": meta}


@router.post("/interview/{iid}/finish")
def interview_finish(iid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    iv = db.get(Interview, iid)
    if iv is None or iv.student_id != scope.principal.pid:
        raise NOT_FOUND
    if iv.status == "completed":
        return {"interview_id": iv.id, "rubric": iv.rubric_json, "overall": iv.overall}
    answered = [t for t in iv.transcript_json if t.get("answer")]
    rubric, meta = IV.score(iv.role, answered)
    iv.rubric_json = {**rubric, "ai": meta}
    iv.overall = rubric["score"]
    iv.status = "completed"
    s = _me(db, scope)
    activity(db, s.user_id, "interview", 20)
    rating = GM.update_rating(db, s.user_id, rubric["score"] / 100, difficulty=1400)
    db.commit()
    return {"interview_id": iv.id, "rubric": iv.rubric_json, "overall": iv.overall, "rating": rating}


@router.get("/interviews")
def interviews(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Interview).where(Interview.student_id == scope.principal.pid).order_by(Interview.id.desc()).limit(10))
    return {"interviews": [{"interview_id": i.id, "role": i.role, "status": i.status, "overall": i.overall,
                            "created_at": i.created_at.isoformat(), "rubric": i.rubric_json,
                            "transcript": [{"question": t["question"], "answer": t.get("answer"), "feedback": t.get("feedback")}
                                           for t in i.transcript_json]} for i in rows]}


# ------------------------------------------------------------------ opportunities
@router.get("/opportunities")
def opportunities(view: str | None = None, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    return {"opportunities": OP.list_for_student(db, _me(db, scope), view)}


@router.get("/opportunities/{oid}")
def opportunity(oid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    o = db.get(Opportunity, oid)
    if o is None or (o.posted_by_role == "admin" and not o.verified):
        raise NOT_FOUND
    app = db.scalar(select(Application).where(Application.opportunity_id == o.id, Application.student_id == s.id))
    return OP.opp_dict(db, o, {"match": OP.match_for(db, s, o), "application_status": app.status if app else None,
                               "application_id": app.id if app else None})


class ApplyIn(BaseModel):
    cover_note: str = Field("", max_length=500)


@router.post("/opportunities/{oid}/apply")
def apply(oid: int, body: ApplyIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    a = OP.apply(db, scope, _me(db, scope), oid, body.cover_note)
    return {"application_id": a.id, "status": a.status, "match_pct": a.match_score}


@router.get("/applications")
def applications(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Application).where(Application.student_id == scope.principal.pid).order_by(Application.created_at.desc()))
    return {"applications": [{"application_id": a.id, "status": a.status, "match_pct": a.match_score,
                              "applied_at": a.created_at.isoformat() if a.created_at else None,
                              "opportunity": OP.opp_dict(db, a.opportunity), "timeline": OP.timeline(db, a)} for a in rows]}


@router.post("/applications/{app_id}/withdraw")
def withdraw(app_id: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    a = OP.set_status(db, scope, app_id, "withdrawn", "Withdrawn by student")
    return {"application_id": a.id, "status": a.status}


# ------------------------------------------------------------------ fees
@router.get("/fees")
def fees(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    sid = scope.principal.pid
    invs = db.scalars(select(FeeInvoice).where(FeeInvoice.student_id == sid).order_by(FeeInvoice.id.desc())).all()
    pays = db.scalars(select(FeePayment).join(FeeInvoice).where(FeeInvoice.student_id == sid).order_by(FeePayment.paid_on.desc())).all()
    ws = db.scalars(select(FeeWaiver).where(FeeWaiver.student_id == sid).order_by(FeeWaiver.id.desc())).all()
    return {"invoices": [FE.invoice_dict(i) for i in invs], "payments": [FE.payment_dict(p) for p in pays],
            "waivers": [{"waiver_id": w.id, "type": w.type, "requested_amount": w.requested_amount, "reason": w.reason,
                         "status": w.status, "remarks": w.remarks, "created_at": w.created_at.isoformat(),
                         "term": db.get(Term, w.term_id).code} for w in ws],
            "notice": "Payments here are simulated for the demo. No card, UPI or bank details are collected."}


class PayIn(BaseModel):
    invoice_id: int
    channel: str
    outcome: str = Field("success", pattern="^(success|failure)$")
    idempotency_key: str = Field(min_length=8, max_length=64)


@router.post("/fees/pay")
def pay(body: PayIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    p = FE.pay_simulated(db, scope, _me(db, scope), body.invoice_id, body.channel, body.outcome, body.idempotency_key)
    return {"payment": FE.payment_dict(p), "invoice": FE.invoice_dict(p.invoice)}


@router.get("/fees/payments/{pid}/receipt.pdf")
def receipt(pid: int, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> Response:
    p = db.get(FeePayment, pid)
    if p is None or p.invoice.student_id != scope.principal.pid:
        raise NOT_FOUND
    if p.status not in ("success", "verified"):
        raise HTTPException(400, "Receipts are available for successful payments only")
    pdf = FE.receipt_pdf(p, _me(db, scope))
    return Response(pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="receipt_{p.reference}.pdf"'})


class WaiverIn(BaseModel):
    type: str = Field(pattern="^(merit|need|sports|sibling|other)$")
    requested_amount: float = Field(gt=0)
    reason: str = Field(min_length=20, max_length=1000)


@router.post("/fees/waivers")
def request_waiver(body: WaiverIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    term = A.current_term(db)
    inv = db.scalar(select(FeeInvoice).where(FeeInvoice.student_id == s.id, FeeInvoice.term_id == term.id))
    if inv is None:
        raise HTTPException(400, "No invoice for the current term")
    if body.requested_amount > FE.balance(inv):
        raise HTTPException(400, f"You can request at most the outstanding balance ({inr(FE.balance(inv))})")
    if db.scalar(select(FeeWaiver.id).where(FeeWaiver.student_id == s.id, FeeWaiver.term_id == term.id, FeeWaiver.status == "submitted")):
        raise HTTPException(409, "You already have a waiver request under review")
    w = FeeWaiver(student_id=s.id, term_id=term.id, type=body.type, requested_amount=round(body.requested_amount, 2),
                  reason=body.reason.strip(), status="submitted")
    db.add(w)
    audit(db, scope, "waiver.request", "student", s.id)
    db.commit()
    return {"waiver_id": w.id, "status": w.status}


# ------------------------------------------------------------------ feedback
@router.get("/feedback")
def feedback_list(scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    s = _me(db, scope)
    done = set(db.scalars(select(FeedbackSubmission.offering_id).where(FeedbackSubmission.student_id == s.id)))
    return {"courses": [{**A.offering_label(o), "submitted": o.id in done} for o in current_offerings(db, s.id)],
            "privacy": "Your feedback is stored without your name or roll number. Professors only see it once at least "
                       f"{FB.settings.feedback_min_k} students have responded."}


class FeedbackIn(BaseModel):
    ratings: dict[str, int]
    comment: str = Field("", max_length=1000)


@router.post("/feedback/{oid}")
def feedback_submit(oid: int, body: FeedbackIn, scope: Scope = Depends(stu), db: Session = Depends(get_db)) -> dict:
    o = _my_offering(db, scope, oid)
    term = A.current_term(db)
    if o.term_id != term.id:
        raise HTTPException(400, "Feedback is open for current-term courses only")
    FB.submit(db, o.id, scope.principal.pid, term.id, body.ratings, body.comment)
    activity(db, scope.principal.user_id, "feedback", 5)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ gamification
