"""Per-student computations: current offerings, forecasts, skill vector, Unified Context Layer (§10.6)."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..ml import pipeline as ML
from ..models import Application, Assessment, Course, Enrollment, FinalGrade, Offering, Opportunity, Rating, Resume, Student
from . import academics as A


def current_offerings(db: Session, student_id: int) -> list[Offering]:
    term = A.current_term(db)
    return list(db.scalars(select(Offering).join(Enrollment, Enrollment.offering_id == Offering.id)
                           .where(Enrollment.student_id == student_id, Offering.term_id == term.id, Enrollment.status == "enrolled")
                           .order_by(Offering.id)))


def offering_ctx(db: Session, offering: Offering) -> dict:
    """Per-offering data shared by every student's feature row (avoids N repeated queries)."""
    conducted = A.conducted_assessments(db, offering.id)
    all_asmts = list(db.scalars(select(Assessment).where(Assessment.offering_id == offering.id)))
    return {"conducted": conducted, "total_w": sum(a.weight_pct for a in all_asmts) or 100.0,
            "matrix": A.score_matrix(db, offering.id), "att": A.attendance_map(db, offering.id)}


def course_features(db: Session, student: Student, offering: Offering, cg: float | None = None, octx: dict | None = None) -> dict:
    from .grading import AssessmentSpec, weighted_total
    c = octx or offering_ctx(db, offering)
    conducted, total_w = c["conducted"], c["total_w"]
    cov = sum(a.weight_pct for a in conducted) / total_w
    m = c["matrix"].get(student.id, {})
    specs = [AssessmentSpec(a.id, a.max_marks, a.weight_pct) for a in conducted]
    by_date = sorted(conducted, key=lambda a: (a.held_on is None, a.held_on))
    early_specs, acc = [], 0.0
    for a in by_date:  # first ~30% of course weight
        if acc >= 0.30 * total_w and early_specs:
            break
        early_specs.append(AssessmentSpec(a.id, a.max_marks, a.weight_pct))
        acc += a.weight_pct
    att = c["att"].get(student.id, {}).get("pct")
    return {"attendance_pct": att, "early_pct": weighted_total(early_specs, m) if early_specs else None,
            "internal_pct": weighted_total(specs, m) if specs else None, "prep_level": student.prep_level,
            "prior_cgpa": cg if cg is not None else A.cgpa(db, student.id), "_coverage": round(cov, 2)}


def class_means(db: Session, offering: Offering, octx: dict | None = None) -> dict:
    ids = A.enrolled_ids(db, offering.id)
    students = {s.id: s for s in db.scalars(select(Student).where(Student.id.in_(ids)))}
    cg = A.cgpa_map(db, ids)
    c = octx or offering_ctx(db, offering)
    vals: dict[str, list[float]] = {}
    for sid, s in students.items():
        f = course_features(db, s, offering, cg.get(sid), c)
        for k, v in f.items():
            if v is not None and not k.startswith("_"):
                vals.setdefault(k, []).append(float(v))
    return {k: sum(v) / len(v) for k, v in vals.items() if v}


def forecast(db: Session, student: Student, offering: Offering, means: dict | None = None, octx: dict | None = None,
             cg: float | None = None) -> dict | None:
    feats = course_features(db, student, offering, cg, octx)
    fc = ML.predict_one(db, feats, means)
    if fc is None:
        return None
    return {"predicted_pct": fc.predicted_pct, "band": fc.band, "model_version": fc.model_version, "model_kind": fc.kind,
            "factors": fc.factors, "features": {k: v for k, v in feats.items() if not k.startswith("_")},
            "coverage": feats["_coverage"]}


def offering_forecasts(db: Session, offering: Offering) -> dict[int, dict | None]:
    """Forecast every enrolled student of one offering with shared queries and one batched model call."""
    c = offering_ctx(db, offering)
    means = class_means(db, offering, c)
    ids = A.enrolled_ids(db, offering.id)
    cg = A.cgpa_map(db, ids)
    studs = {s.id: s for s in db.scalars(select(Student).where(Student.id.in_(ids)))}
    sids = [sid for sid in ids if sid in studs]
    feats = [course_features(db, studs[sid], offering, cg.get(sid), c) for sid in sids]
    out: dict[int, dict | None] = {}
    for sid, f, fc in zip(sids, feats, ML.predict_many(db, feats, means)):
        out[sid] = None if fc is None else {
            "predicted_pct": fc.predicted_pct, "band": fc.band, "model_version": fc.model_version, "model_kind": fc.kind,
            "factors": fc.factors, "features": {k: v for k, v in f.items() if not k.startswith("_")}, "coverage": f["_coverage"]}
    return out


def skill_vector(db: Session, student: Student) -> dict[str, float]:
    """Profile skills (1.0), latest resume skills (1.0), and skills of completed courses weighted by grade point."""
    vec: dict[str, float] = {}

    def add(skill: str, w: float) -> None:
        k = skill.strip()
        if k:
            vec[k] = max(vec.get(k, 0.0), round(w, 2))

    for s in student.skills_json or []:
        add(s, 1.0)
    res = db.scalar(select(Resume).where(Resume.student_id == student.id).order_by(Resume.id.desc()))
    if res:
        for s in res.skills_json or []:
            add(s, 1.0)
    rows = db.execute(select(Course.skills_json, FinalGrade.grade_point).join(Offering, Offering.course_id == Course.id)
                      .join(FinalGrade, FinalGrade.offering_id == Offering.id).where(FinalGrade.student_id == student.id)).all()
    for skills, gp in rows:
        if gp >= 7:
            for s in skills or []:
                add(s, gp / 10.0)
    return vec


def student_context(db: Session, student: Student, page: dict | None = None) -> dict:
    """Unified Context Layer: one compact object shared by every AI feature for this student."""
    cg = A.cgpa(db, student.id)
    courses = []
    for o in current_offerings(db, student.id):
        f = forecast(db, student, o)
        fg = A.published_grade(db, o.id, student.id)
        courses.append({"code": o.course.code, "title": o.course.title, "offering_id": o.id,
                        "grade": fg.grade_label if fg else None, "final_pct": fg.total_pct if fg else None,
                        "attendance_pct": f["features"]["attendance_pct"] if f else None,
                        "marks_pct": f["features"]["internal_pct"] if f else None,
                        "predicted_pct": f["predicted_pct"] if f else None, "band": f["band"] if f else None,
                        "top_factors": [x["label"] for x in (f["factors"] if f else [])][:2]})
    res = db.scalar(select(Resume).where(Resume.student_id == student.id).order_by(Resume.id.desc()))
    apps = db.execute(select(Opportunity.title, Opportunity.organisation, Application.status)
                      .join(Application, Application.opportunity_id == Opportunity.id)
                      .where(Application.student_id == student.id)).all()
    rating = db.get(Rating, student.user_id)
    return {"name": student.user.name, "department": student.department.name, "batch": student.batch.admission_year,
            "semester": student.current_semester, "cgpa": cg, "career_goal": student.career_goal,
            "interests": student.interests_json, "skills": sorted(skill_vector(db, student))[:25],
            "prep_level": student.prep_level, "courses": courses,
            "latest_ats_score": res.ats_score if res else None,
            "applications": [{"title": t, "organisation": org, "status": st} for t, org, st in apps],
            "rating": rating.rating if rating else None, "page": page or {}}
