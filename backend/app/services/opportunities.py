"""Opportunities & Applications (BLUEPRINT §9)."""
from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope
from ..models import Application, ApplicationEvent, Faculty, Opportunity, Resume, Student, User
from . import academics as A
from .audit import activity, audit
from .matching import match
from .students import skill_vector

CAMPUS = ("campus_research", "campus_lab", "campus_ta")
CORPORATE = ("corporate_internship", "corporate_job")
TRANSITIONS = {
    "applied": {"shortlisted", "rejected", "withdrawn"},
    "shortlisted": {"interview", "accepted", "rejected", "withdrawn"},
    "interview": {"accepted", "rejected", "withdrawn"},
    "accepted": set(), "rejected": set(), "withdrawn": set(),
}


def poster_name(db: Session, o: Opportunity) -> str:
    if o.posted_by_role == "faculty":
        f = db.get(Faculty, o.posted_by_id)
        return f"Prof. {f.user.name}" if f else "Faculty"
    return "Placement Cell"


def opp_dict(db: Session, o: Opportunity, extra: dict | None = None) -> dict:
    d = {"id": o.id, "type": o.type, "view": "campus" if o.type in CAMPUS else "corporate", "title": o.title,
         "description": o.description, "organisation": o.organisation, "posted_by": poster_name(db, o),
         "posted_by_role": o.posted_by_role, "eligible_departments": o.eligible_departments_json,
         "eligible_batches": o.eligible_batches_json, "min_cgpa": o.min_cgpa, "skills_required": o.skills_required_json,
         "stipend_or_ctc": o.stipend_or_ctc, "credit_option": o.credit_option, "location": o.location, "mode": o.mode,
         "deadline": o.deadline.isoformat(), "status": o.status, "verified": o.verified,
         "is_demo_company": o.type in CORPORATE}
    if extra:
        d.update(extra)
    return d


def student_profile_for_match(db: Session, s: Student) -> dict:
    return {"skills": skill_vector(db, s), "cgpa": A.cgpa(db, s.id) or 0.0,
            "department_code": s.department.code, "batch_year": s.batch.admission_year}


def match_for(db: Session, s: Student, o: Opportunity, profile: dict | None = None) -> dict:
    prof = profile or student_profile_for_match(db, s)
    return match(prof, {"skills_required": o.skills_required_json, "min_cgpa": o.min_cgpa,
                        "eligible_departments": o.eligible_departments_json, "eligible_batches": o.eligible_batches_json})


def list_for_student(db: Session, s: Student, view: str | None) -> list[dict]:
    q = select(Opportunity).where(Opportunity.status == "open")
    q = q.where((Opportunity.posted_by_role == "faculty") | (Opportunity.verified.is_(True)))  # unverified corporate hidden
    if view == "campus":
        q = q.where(Opportunity.type.in_(CAMPUS))
    elif view == "corporate":
        q = q.where(Opportunity.type.in_(CORPORATE))
    prof = student_profile_for_match(db, s)
    applied = dict(db.execute(select(Application.opportunity_id, Application.status).where(Application.student_id == s.id)).all())
    out = []
    for o in db.scalars(q.order_by(Opportunity.deadline)):
        m = match_for(db, s, o, prof)
        out.append(opp_dict(db, o, {"match": m, "application_status": applied.get(o.id)}))
    out.sort(key=lambda d: (not d["match"]["eligible"], -d["match"]["match_pct"]))
    return out


def apply(db: Session, scope: Scope, s: Student, opp_id: int, cover_note: str) -> Application:
    o = db.get(Opportunity, opp_id)
    if o is None or o.status != "open" or (o.posted_by_role == "admin" and not o.verified):
        raise NOT_FOUND
    if o.deadline < date.today():
        raise HTTPException(400, "The deadline for this opportunity has passed")
    if db.scalar(select(Application.id).where(Application.opportunity_id == o.id, Application.student_id == s.id)):
        raise HTTPException(409, "You have already applied to this opportunity")
    m = match_for(db, s, o)
    if not m["eligible"]:
        raise HTTPException(400, "Not eligible: " + "; ".join(m["reasons"]))
    res = db.scalar(select(Resume).where(Resume.student_id == s.id).order_by(Resume.id.desc()))
    app = Application(opportunity_id=o.id, student_id=s.id, resume_id=res.id if res else None, cover_note=(cover_note or "")[:500],
                      match_score=m["match_pct"], match_breakdown_json=m, status="applied")
    db.add(app)
    db.flush()
    db.add(ApplicationEvent(application_id=app.id, from_status=None, to_status="applied", actor_id=scope.principal.user_id))
    activity(db, s.user_id, "application", 10)
    audit(db, scope, "application.create", "application", app.id, opportunity=o.id)
    db.commit()
    return app


def set_status(db: Session, scope: Scope, app_id: int, to: str, note: str = "") -> Application:
    """Shared by faculty (own postings) and admin (corporate postings)."""
    app = db.get(Application, app_id)
    if app is None:
        raise NOT_FOUND
    o = app.opportunity
    if scope.role == "faculty":
        if not (o.posted_by_role == "faculty" and o.id in scope.posting_ids):
            raise NOT_FOUND
    elif scope.role == "admin":
        if o.posted_by_role != "admin":
            raise HTTPException(403, "Campus postings are managed by the professor who posted them")
    elif scope.role == "student":
        if app.student_id != scope.principal.pid:
            raise NOT_FOUND
        if to != "withdrawn":
            raise HTTPException(403, "Students can only withdraw an application")
    if to not in TRANSITIONS.get(app.status, set()):
        raise HTTPException(400, f"Cannot move an application from {app.status} to {to}")
    db.add(ApplicationEvent(application_id=app.id, from_status=app.status, to_status=to, actor_id=scope.principal.user_id,
                            note=(note or "")[:300]))
    app.status = to
    audit(db, scope, "application.status", "application", app.id, to=to)
    db.commit()
    return app


def applicants(db: Session, o: Opportunity) -> list[dict]:
    rows = db.scalars(select(Application).where(Application.opportunity_id == o.id).order_by(Application.match_score.desc()))
    cg = A.cgpa_map(db)
    out = []
    for a in rows:
        s: Student = a.student
        res = db.get(Resume, a.resume_id) if a.resume_id else None
        m = a.match_breakdown_json or match_for(db, s, o)
        out.append({"application_id": a.id, "status": a.status, "match_pct": a.match_score or m.get("match_pct", 0),
                    "matched_skills": m.get("matched_skills", []), "missing_skills": m.get("missing_skills", []),
                    "cover_note": a.cover_note, "applied_at": a.created_at.isoformat() if a.created_at else None,
                    "student": {"student_id": s.id, "name": s.user.name, "roll_no": s.roll_no, "department": s.department.code,
                                "batch": s.batch.admission_year, "cgpa": cg.get(s.id)},
                    "resume": {"id": res.id, "filename": res.filename, "ats_score": res.ats_score, "excerpt": res.text[:600]} if res else None})
    return out


def timeline(db: Session, app: Application) -> list[dict]:
    evs = db.scalars(select(ApplicationEvent).where(ApplicationEvent.application_id == app.id).order_by(ApplicationEvent.at, ApplicationEvent.id))
    return [{"from": e.from_status, "to": e.to_status, "note": e.note, "at": e.at.isoformat() if e.at else None} for e in evs]


def funnel(db: Session) -> dict:
    stages = ["applied", "shortlisted", "interview", "accepted"]
    reached = {st: 0 for st in stages}
    by_dept: dict[str, dict] = {}
    by_company: dict[str, dict] = {}
    for a in db.scalars(select(Application).join(Opportunity).where(Opportunity.posted_by_role == "admin")):
        evs = {e["to"] for e in timeline(db, a)} | {a.status}
        dept = a.student.department.code
        comp = a.opportunity.organisation
        for st in stages:
            if st in evs:
                reached[st] += 1
                by_dept.setdefault(dept, {s: 0 for s in stages})[st] += 1
                by_company.setdefault(comp, {s: 0 for s in stages})[st] += 1
    return {"stages": stages, "overall": reached, "by_department": by_dept, "by_company": by_company}
