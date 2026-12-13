"""Admin portal: institute-wide (BLUEPRINT §6, §7, §9, §10a, §11, §12)."""
from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope, require_role
from ..db import get_db
from ..llm.router import get_router
from ..ml import pipeline as ML
from ..models import (Admin, Applicant, CampusActivity, AuditLog, Batch, Department, DriftReport, Enrollment, Faculty, FeeInvoice, FeePayment, FeeWaiver,
                      ModelVersion, Offering, Opportunity, Student, TeachingAssignment, User)
from ..services import academics as A
from ..services import admission as AD
from ..services import fees as FE
from ..services import opportunities as OP
from ..services.audit import audit
from ..services.students import current_offerings, offering_forecasts, student_context

router = APIRouter(prefix="/api/admin", tags=["admin"])
adm = require_role("admin")


# ------------------------------------------------------------------ overview
@router.get("/overview")
def overview(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    term = A.current_term(db)
    depts = db.scalars(select(Department).order_by(Department.code)).all()
    by_dept = []
    for d in depts:
        n = db.scalar(select(func.count()).select_from(Student).where(Student.department_id == d.id))
        nf = db.scalar(select(func.count()).select_from(Faculty).where(Faculty.department_id == d.id))
        by_dept.append({"code": d.code, "name": d.name, "students": n, "faculty": nf})
    fees = db.execute(select(FeeInvoice.status, func.count(), func.sum(FeeInvoice.amount_due), func.sum(FeeInvoice.amount_paid),
                             func.sum(FeeInvoice.amount_waived)).where(FeeInvoice.term_id == term.id).group_by(FeeInvoice.status)).all()
    fee_sum = {st: {"count": n, "due": round(d or 0), "paid": round(p or 0), "waived": round(w or 0)} for st, n, d, p, w in fees}
    tot_due = sum(v["due"] for v in fee_sum.values())
    tot_paid = sum(v["paid"] for v in fee_sum.values())
    # Risk across current offerings (computed live from the champion model).
    risk = Counter()
    for o in db.scalars(select(Offering).where(Offering.term_id == term.id)):
        for f in offering_forecasts(db, o).values():
            if f:
                risk[(o.course.department.code, f["band"])] += 1
    risk_rows = [{"department": d.code, "at_risk": risk[(d.code, "at_risk")], "watch": risk[(d.code, "watch")],
                  "on_track": risk[(d.code, "on_track")]} for d in depts]
    st = get_router().status()
    return {"term": term.code, "departments": by_dept, "fees": fee_sum,
            "collection_pct": round(100 * tot_paid / tot_due, 1) if tot_due else None,
            "pending_verifications": db.scalar(select(func.count()).select_from(FeePayment).where(FeePayment.status == "pending_verification")),
            "pending_waivers": db.scalar(select(func.count()).select_from(FeeWaiver).where(FeeWaiver.status == "submitted")),
            "pending_activities": db.scalar(select(func.count()).select_from(CampusActivity).where(CampusActivity.status == "pending")),
            "risk_by_department": risk_rows, "placement": OP.funnel(db),
            "llm": {"fallbacks": st["fallbacks"], "cache_hit_rate": st["cache_hit_rate"],
                    "configured": [r["provider"] for r in st["chain"] if r["configured"]]}}


# ------------------------------------------------------------------ directory
@router.get("/students")
def students(dept: str | None = None, batch: int | None = None, q: str | None = None, scope: Scope = Depends(adm),
             db: Session = Depends(get_db)) -> dict:
    stmt = select(Student).join(User, User.id == Student.user_id).join(Department).join(Batch)
    if dept:
        stmt = stmt.where(Department.code == dept)
    if batch:
        stmt = stmt.where(Batch.admission_year == batch)
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(User.name.ilike(like) | Student.roll_no.ilike(like))
    rows = db.scalars(stmt.order_by(Student.roll_no).limit(300)).all()
    cg = A.cgpa_map(db, [s.id for s in rows])
    return {"students": [A.student_label(s, cg.get(s.id)) for s in rows]}


@router.get("/students/{sid}")
def student_detail(sid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    s = db.get(Student, sid)
    if s is None:
        raise NOT_FOUND
    inv = db.scalars(select(FeeInvoice).where(FeeInvoice.student_id == s.id).order_by(FeeInvoice.id.desc())).all()
    return {"student": A.student_label(s, A.cgpa(db, s.id)), "context": student_context(db, s), "sgpa": A.sgpa_by_term(db, s.id),
            "invoices": [FE.invoice_dict(i) for i in inv]}


@router.get("/faculty")
def faculty(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    term = A.current_term(db)
    out = []
    for f in db.scalars(select(Faculty).order_by(Faculty.department_id, Faculty.id)):
        offs = db.scalars(select(Offering).join(TeachingAssignment, TeachingAssignment.offering_id == Offering.id)
                          .where(TeachingAssignment.faculty_id == f.id, Offering.term_id == term.id)).all()
        out.append({"faculty_id": f.id, "name": f.user.name, "email": f.user.email, "designation": f.designation, "lab": f.lab,
                    "department": f.department.code, "courses": [A.offering_label(o) for o in offs]})
    return {"faculty": out}


@router.get("/offerings")
def offerings(dept: str | None = None, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    term = A.current_term(db)
    rows = db.scalars(select(Offering).where(Offering.term_id == term.id)).all()
    out = []
    for o in rows:
        if dept and o.course.department.code != dept:
            continue
        tas = db.execute(select(TeachingAssignment.id, Faculty.id, User.name).join(Faculty, Faculty.id == TeachingAssignment.faculty_id)
                         .join(User, User.id == Faculty.user_id).where(TeachingAssignment.offering_id == o.id)).all()
        out.append({**A.offering_label(o), "students": len(A.enrolled_ids(db, o.id)),
                    "faculty": [{"assignment_id": a, "faculty_id": fid, "name": n} for a, fid, n in tas]})
    out.sort(key=lambda x: x["code"])
    return {"term": term.code, "offerings": out}


class AssignIn(BaseModel):
    offering_id: int
    faculty_id: int


@router.post("/assignments")
def assign(body: AssignIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    if db.get(Offering, body.offering_id) is None or db.get(Faculty, body.faculty_id) is None:
        raise NOT_FOUND
    if db.scalar(select(TeachingAssignment.id).where(TeachingAssignment.offering_id == body.offering_id,
                                                     TeachingAssignment.faculty_id == body.faculty_id)):
        raise HTTPException(409, "Already assigned")
    ta = TeachingAssignment(offering_id=body.offering_id, faculty_id=body.faculty_id, role="instructor")
    db.add(ta)
    db.flush()
    audit(db, scope, "assignment.create", "offering", body.offering_id, faculty=body.faculty_id)
    db.commit()
    return {"assignment_id": ta.id}


@router.delete("/assignments/{aid}")
def unassign(aid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    ta = db.get(TeachingAssignment, aid)
    if ta is None:
        raise NOT_FOUND
    audit(db, scope, "assignment.delete", "offering", ta.offering_id, faculty=ta.faculty_id)
    db.delete(ta)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ fees
@router.get("/fees/invoices")
def invoices(status: str | None = None, dept: str | None = None, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    term = A.current_term(db)
    stmt = select(FeeInvoice, Student).join(Student, Student.id == FeeInvoice.student_id).join(Department).where(FeeInvoice.term_id == term.id)
    if status:
        stmt = stmt.where(FeeInvoice.status == status)
    if dept:
        stmt = stmt.where(Department.code == dept)
    rows = db.execute(stmt.order_by(FeeInvoice.due_date, Student.roll_no)).all()
    return {"term": term.code, "invoices": [{**FE.invoice_dict(i), "student": A.student_label(s)} for i, s in rows]}


@router.get("/fees/payments")
def payments(status: str | None = None, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    stmt = select(FeePayment, Student).join(FeeInvoice, FeeInvoice.id == FeePayment.invoice_id).join(Student, Student.id == FeeInvoice.student_id)
    if status:
        stmt = stmt.where(FeePayment.status == status)
    rows = db.execute(stmt.order_by(FeePayment.paid_on.desc()).limit(300)).all()
    return {"payments": [{**FE.payment_dict(p), "student": A.student_label(s)} for p, s in rows]}


class OfflineIn(BaseModel):
    invoice_id: int
    amount: float = Field(gt=0)
    channel: str
    reference: str | None = Field(None, max_length=30)


@router.post("/fees/payments")
def record_payment(body: OfflineIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    p = FE.record_offline(db, scope, body.invoice_id, body.amount, body.channel, body.reference)
    return FE.payment_dict(p)


@router.post("/fees/payments/{pid}/verify")
def verify_payment(pid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    p = FE.verify(db, scope, pid)
    return {"payment": FE.payment_dict(p), "invoice": FE.invoice_dict(p.invoice)}


@router.get("/fees/waivers")
def waivers(status: str | None = None, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    stmt = select(FeeWaiver, Student).join(Student, Student.id == FeeWaiver.student_id)
    if status:
        stmt = stmt.where(FeeWaiver.status == status)
    rows = db.execute(stmt.order_by(FeeWaiver.created_at.desc())).all()
    cg = A.cgpa_map(db, [s.id for _, s in rows])
    return {"waivers": [{"waiver_id": w.id, "type": w.type, "requested_amount": w.requested_amount, "reason": w.reason,
                         "status": w.status, "remarks": w.remarks, "created_at": w.created_at.isoformat(),
                         "student": A.student_label(s, cg.get(s.id))} for w, s in rows]}


class DecideIn(BaseModel):
    decision: str
    remarks: str
    amount: float | None = Field(None, gt=0)


@router.post("/fees/waivers/{wid}/decide")
def decide(wid: int, body: DecideIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    w = FE.decide_waiver(db, scope, wid, body.decision, body.remarks, body.amount)
    return {"waiver_id": w.id, "status": w.status}


@router.get("/fees/export.csv")
def fees_export(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> Response:
    data = invoices(None, None, scope, db)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["roll_no", "name", "department", "term", "amount_due", "amount_paid", "amount_waived", "balance", "due_date", "status"])
    for i in data["invoices"]:
        s = i["student"]
        w.writerow([s["roll_no"], s["name"], s["department"], i["term"], i["amount_due"], i["amount_paid"], i["amount_waived"],
                    i["balance"], i["due_date"], i["status"]])
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="fees.csv"'})


# ------------------------------------------------------------------ admissions
@router.get("/admissions/peers")
def peers(scope: Scope = Depends(adm)) -> dict:
    return {"peers": AD.peer_institutes()}


@router.get("/admissions/analytics")
def admissions_analytics(peer: str = "National Institute of Technology, Tiruchirappalli", scope: Scope = Depends(adm),
                         db: Session = Depends(get_db)) -> dict:
    if peer not in AD.peer_institutes():
        raise HTTPException(400, "Choose a peer institute from the list")
    apps = [{"rank": a.rank, "category": a.category, "preferences": a.preferences_json}
            for a in db.scalars(select(Applicant).where(Applicant.exam == "JEE"))]
    cat = Counter(a["category"] for a in apps)
    ranks = sorted(a["rank"] for a in apps)
    buckets = [(0, 10000), (10000, 25000), (25000, 50000), (50000, 100000), (100000, 10**9)]
    hist = [{"range": f"{lo // 1000}k–{hi // 1000}k" if hi < 10**9 else f"{lo // 1000}k+",
             "count": sum(1 for r in ranks if lo <= r < hi)} for lo, hi in buckets]
    return {"applicants": len(apps), "by_category": dict(cat), "rank_histogram": hist, **AD.batch_analytics(apps, peer),
            "note_data": "Applicants are synthetic (demo). Cut-offs come from official JoSAA closing ranks."}


# ------------------------------------------------------------------ corporate opportunities & placement
class CorporateIn(BaseModel):
    type: str = Field(pattern="^(corporate_internship|corporate_job)$")
    title: str = Field(min_length=5, max_length=120)
    organisation: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=20, max_length=3000)
    eligible_departments: list[str] = Field(default_factory=list)
    eligible_batches: list[int] = Field(default_factory=list)
    min_cgpa: float = Field(0, ge=0, le=10)
    skills_required: list[str] = Field(default_factory=list, max_length=12)
    stipend_or_ctc: str = ""
    location: str = ""
    mode: str = Field("onsite", pattern="^(onsite|remote|hybrid)$")
    deadline: date
    verified: bool = False


@router.get("/opportunities")
def corp_list(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    out = []
    for o in db.scalars(select(Opportunity).order_by(Opportunity.posted_by_role, Opportunity.deadline.desc())):
        apps = OP.applicants(db, o)
        out.append(OP.opp_dict(db, o, {"applicants": len(apps), "status_counts": dict(Counter(a["status"] for a in apps)),
                                        "manageable": o.posted_by_role == "admin"}))
    return {"opportunities": out}


@router.post("/opportunities")
def corp_create(body: CorporateIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    org = body.organisation.strip()
    if "(demo)" not in org.lower():
        org += " (demo)"  # every company in this build is fictional and labelled
    o = Opportunity(type=body.type, title=body.title.strip(), description=body.description.strip(), organisation=org,
                    posted_by_role="admin", posted_by_id=db.scalar(select(Admin.id).where(Admin.user_id == scope.principal.user_id)),
                    department_id=None, eligible_departments_json=body.eligible_departments, eligible_batches_json=body.eligible_batches,
                    min_cgpa=body.min_cgpa, skills_required_json=body.skills_required, stipend_or_ctc=body.stipend_or_ctc,
                    credit_option=False, location=body.location, mode=body.mode, deadline=body.deadline, status="open", verified=body.verified)
    db.add(o)
    db.flush()
    audit(db, scope, "opportunity.create", "opportunity", o.id)
    db.commit()
    return OP.opp_dict(db, o)


class CorpPatch(BaseModel):
    status: str | None = Field(None, pattern="^(open|closed)$")
    verified: bool | None = None


@router.patch("/opportunities/{oid}")
def corp_patch(oid: int, body: CorpPatch, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    o = db.get(Opportunity, oid)
    if o is None:
        raise NOT_FOUND
    if o.posted_by_role != "admin":
        raise HTTPException(403, "Campus postings are managed by the professor who posted them")
    if body.status:
        o.status = body.status
    if body.verified is not None:
        o.verified = body.verified
    audit(db, scope, "opportunity.update", "opportunity", o.id, status=o.status, verified=o.verified)
    db.commit()
    return OP.opp_dict(db, o)


@router.get("/opportunities/{oid}/applicants")
def corp_applicants(oid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    o = db.get(Opportunity, oid)
    if o is None:
        raise NOT_FOUND
    return {"opportunity": OP.opp_dict(db, o), "applicants": OP.applicants(db, o), "manageable": o.posted_by_role == "admin"}


class AppStatusIn(BaseModel):
    status: str
    note: str = ""


@router.patch("/applications/{app_id}")
def corp_app_status(app_id: int, body: AppStatusIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    a = OP.set_status(db, scope, app_id, body.status, body.note)
    return {"application_id": a.id, "status": a.status}


@router.get("/placement/funnel")
def placement(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    return OP.funnel(db)


# ------------------------------------------------------------------ MLOps
def _mv(m: ModelVersion) -> dict:
    return {"version": m.version, "kind": m.kind, "algorithm": m.algorithm, "metrics": m.metrics_json, "is_champion": m.is_champion,
            "data_hash": m.data_hash, "eval_set_hash": m.eval_set_hash, "created_at": m.created_at.isoformat()}


@router.get("/mlops")
def mlops(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    vs = db.scalars(select(ModelVersion).order_by(ModelVersion.created_at.desc())).all()
    dr = db.scalars(select(DriftReport).order_by(DriftReport.created_at.desc()).limit(5)).all()
    hist = ML.history_frame(db)
    return {"versions": [_mv(m) for m in vs], "training_rows": len(hist),
            "drift": [{"model_version": d.model_version, "features": d.features_json, "any_drift": d.any_drift,
                       "created_at": d.created_at.isoformat()} for d in dr],
            "bands": {"at_risk": "< 40%", "watch": "40–55%", "on_track": "≥ 55%"}}


@router.post("/mlops/train/{kind}")
def mlops_train(kind: str, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    if kind not in ("early", "full"):
        raise HTTPException(400, "kind must be early or full")
    res = ML.train(db, kind)
    audit(db, scope, "model.train", "model", res.get("version", kind), promoted=res.get("promoted"))
    db.commit()
    return res


class RollbackIn(BaseModel):
    version: str


@router.post("/mlops/rollback")
def mlops_rollback(body: RollbackIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    try:
        ML.rollback(db, body.version)
    except (KeyError, ValueError, FileNotFoundError):
        raise HTTPException(404, "Unknown model version")
    audit(db, scope, "model.rollback", "model", body.version)
    db.commit()
    return {"ok": True, "champion": body.version}


@router.post("/mlops/drift")
def mlops_drift(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    import pandas as pd
    term = A.current_term(db)
    from ..services.students import course_features
    rows = []
    for o in db.scalars(select(Offering).where(Offering.term_id == term.id)):
        ids = A.enrolled_ids(db, o.id)
        cg = A.cgpa_map(db, ids)
        for sid in ids:
            f = course_features(db, db.get(Student, sid), o, cg.get(sid))
            rows.append({k: v for k, v in f.items() if not k.startswith("_")})
    res = ML.drift(db, pd.DataFrame(rows))
    audit(db, scope, "model.drift_check", "model", res.get("model_version", ""), any_drift=res.get("any_drift"))
    db.commit()
    return res


# ------------------------------------------------------------------ LLM reliability
@router.get("/llm/status")
def llm_status(scope: Scope = Depends(adm)) -> dict:
    return get_router().status()


class ChaosIn(BaseModel):
    provider: str
    disabled: bool


@router.post("/llm/chaos")
def llm_chaos(body: ChaosIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    try:
        get_router().set_chaos(body.provider, body.disabled)
    except KeyError:
        raise HTTPException(404, "Unknown provider")
    audit(db, scope, "llm.chaos", "provider", body.provider, disabled=body.disabled)
    db.commit()
    return get_router().status()


@router.post("/llm/probe")
def llm_probe(scope: Scope = Depends(adm)) -> dict:
    """Run one small uncached request through the chain so the panel can show which provider answered."""
    from ..llm.schemas import MatchNoteOut
    res = get_router().generate("probe", "Reply with a JSON object {\"note\": \"ok\"}.", "Health probe.", MatchNoteOut,
                                lambda: {"note": "fallback"}, cache=False, temperature=0)
    return {"result": res.data.model_dump(), **res.meta()}


# ------------------------------------------------------------------ audit
@router.get("/audit")
def audit_log(limit: int = 100, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(AuditLog, User.name).outerjoin(User, User.id == AuditLog.actor_id)
                      .order_by(AuditLog.at.desc()).limit(min(500, limit))).all()
    return {"events": [{"at": a.at.isoformat(), "actor": n, "role": a.role, "action": a.action, "target_type": a.target_type,
                        "target_id": a.target_id, "details": a.details_json} for a, n in rows]}


_ = (Enrollment, current_offerings)


# ------------------------------------------------------------------ institute site: profile, news, calendar
from datetime import date as _date  # noqa: E402

from ..models import CalendarEvent, CampusActivity, NewsItem, Setting  # noqa: E402
from ..services import campus_score as CS  # noqa: E402


class ProfileIn(BaseModel):
    profile: dict


@router.get("/site")
def site(scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    s = db.get(Setting, "institute")
    news = db.scalars(select(NewsItem).order_by(NewsItem.published_on.desc()))
    cal = db.scalars(select(CalendarEvent).order_by(CalendarEvent.start))
    return {"profile": s.value_json if s else {},
            "news": [{"id": n.id, "title": n.title, "summary": n.summary, "body": n.body, "category": n.category,
                      "published_on": n.published_on.isoformat(), "pinned": n.pinned, "status": n.status} for n in news],
            "calendar": [{"id": e.id, "academic_year": e.academic_year, "semester": e.semester, "kind": e.kind, "title": e.title,
                          "start": e.start.isoformat(), "end": e.end.isoformat() if e.end else None} for e in cal]}


@router.put("/site/profile")
def save_profile(body: ProfileIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    allowed = {"name", "short", "motto", "city", "established", "campus_acres", "about", "facts", "rankings", "accreditation", "note"}
    clean = {k: v for k, v in body.profile.items() if k in allowed}
    s = db.get(Setting, "institute") or Setting(key="institute", value_json={})
    s.value_json = {**(s.value_json or {}), **clean}
    db.merge(s)
    audit(db, scope, "site.profile", "setting", "institute", fields=sorted(clean))
    db.commit()
    return {"profile": s.value_json}


class NewsIn(BaseModel):
    title: str = Field(min_length=5, max_length=160)
    summary: str = Field(min_length=10, max_length=400)
    body: str = Field("", max_length=8000)
    category: str = Field("campus", pattern="^(academics|research|placements|sports|culture|campus)$")
    published_on: _date
    pinned: bool = False
    status: str = Field("published", pattern="^(published|draft)$")


@router.post("/site/news")
def add_news(body: NewsIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    n = NewsItem(**body.model_dump())
    db.add(n)
    db.flush()
    audit(db, scope, "news.add", "news", n.id)
    db.commit()
    return {"id": n.id}


@router.put("/site/news/{nid}")
def edit_news(nid: int, body: NewsIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    n = db.get(NewsItem, nid)
    if n is None:
        raise HTTPException(404, "Not found")
    for k, v in body.model_dump().items():
        setattr(n, k, v)
    audit(db, scope, "news.edit", "news", nid)
    db.commit()
    return {"id": n.id}


@router.delete("/site/news/{nid}")
def delete_news(nid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    n = db.get(NewsItem, nid)
    if n is None:
        raise HTTPException(404, "Not found")
    db.delete(n)
    audit(db, scope, "news.delete", "news", nid)
    db.commit()
    return {"ok": True}


class EventIn(BaseModel):
    academic_year: str = Field(pattern=r"^\d{4}-\d{2}$")
    semester: str = Field(min_length=3, max_length=20)
    kind: str = Field(pattern="^(teaching|exam|holiday|registration|break|event|deadline)$")
    title: str = Field(min_length=3, max_length=160)
    start: _date
    end: _date | None = None


@router.post("/site/calendar")
def add_event(body: EventIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    if body.end and body.end < body.start:
        raise HTTPException(400, "The end date is before the start date")
    e = CalendarEvent(**body.model_dump())
    db.add(e)
    db.flush()
    audit(db, scope, "calendar.add", "calendar", e.id)
    db.commit()
    return {"id": e.id}


@router.delete("/site/calendar/{eid}")
def delete_event(eid: int, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    e = db.get(CalendarEvent, eid)
    if e is None:
        raise HTTPException(404, "Not found")
    db.delete(e)
    audit(db, scope, "calendar.delete", "calendar", eid)
    db.commit()
    return {"ok": True}


# ------------------------------------------------------------------ student activities (campus score)
@router.get("/activities")
def activities(status: str = "pending", scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    q = select(CampusActivity, Student).join(Student, Student.id == CampusActivity.student_id)
    if status != "all":
        q = q.where(CampusActivity.status == status)
    rows = db.execute(q.order_by(CampusActivity.occurred_on.desc()).limit(200)).all()
    counts = dict(db.execute(select(CampusActivity.status, func.count()).group_by(CampusActivity.status)).all())
    return {"counts": counts, "rules": CS.rules(),
            "items": [{"id": a.id, "student": s.user.name, "roll_no": s.roll_no, "department": s.department.code, "category": a.category,
                       "title": a.title, "level": CS.LEVELS.get(a.level, a.level), "result": CS.RESULTS.get(a.result, a.result),
                       "points": a.points, "date": a.occurred_on.isoformat(), "status": a.status, "evidence": a.evidence} for a, s in rows]}


class ActivityDecideIn(BaseModel):
    decision: str = Field(pattern="^(verified|rejected)$")


@router.post("/activities/{aid}/decide")
def decide_activity(aid: int, body: ActivityDecideIn, scope: Scope = Depends(adm), db: Session = Depends(get_db)) -> dict:
    a = db.get(CampusActivity, aid)
    if a is None:
        raise HTTPException(404, "Not found")
    if a.status != "pending":
        raise HTTPException(409, "This claim was already decided")
    a.status = body.decision
    a.decided_by = scope.principal.user_id
    audit(db, scope, f"activity.{body.decision}", "activity", aid, points=a.points)
    db.commit()
    return {"id": a.id, "status": a.status}
