"""Shared academic computations: CGPA, attendance, weighted marks, current term."""
from __future__ import annotations

from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import (
    Assessment, AssessmentScore, AttendanceRecord, AttendanceSession, Course, Enrollment, FinalGrade, GradingCurve,
    Offering, Student, Term,
)
from .grading import AssessmentSpec, weighted_total


def current_term(db: Session) -> Term:
    t = db.scalar(select(Term).where(Term.is_current))
    if t is None:
        raise RuntimeError("No current term configured")
    return t


def cgpa_map(db: Session, student_ids: list[int] | None = None) -> dict[int, float | None]:
    q = (select(FinalGrade.student_id, func.sum(FinalGrade.grade_point * Course.credits), func.sum(Course.credits))
         .select_from(FinalGrade).join(Offering, FinalGrade.offering_id == Offering.id).join(Course, Course.id == Offering.course_id)
         .group_by(FinalGrade.student_id))
    if student_ids is not None:
        q = q.where(FinalGrade.student_id.in_(student_ids))
    out = {sid: round(num / den, 2) if den else None for sid, num, den in db.execute(q)}
    if student_ids is not None:
        for sid in student_ids:
            out.setdefault(sid, None)
    return out


def cgpa(db: Session, student_id: int) -> float | None:
    return cgpa_map(db, [student_id]).get(student_id)


def sgpa_by_term(db: Session, student_id: int) -> list[dict]:
    q = (select(Term.code, func.sum(FinalGrade.grade_point * Course.credits), func.sum(Course.credits))
         .select_from(FinalGrade).join(Offering, FinalGrade.offering_id == Offering.id).join(Course, Course.id == Offering.course_id)
         .join(Term, Term.id == Offering.term_id).where(FinalGrade.student_id == student_id).group_by(Term.code).order_by(Term.code))
    return [{"term": code, "sgpa": round(n / d, 2)} for code, n, d in db.execute(q) if d]


def attendance_map(db: Session, offering_id: int) -> dict[int, dict]:
    """student_id -> {present, total, pct}. Late counts as present; excused is removed from the denominator."""
    rows = db.execute(select(AttendanceRecord.student_id, AttendanceRecord.status)
                      .join(AttendanceSession, AttendanceSession.id == AttendanceRecord.session_id)
                      .where(AttendanceSession.offering_id == offering_id)).all()
    acc: dict[int, list[int]] = defaultdict(lambda: [0, 0])
    for sid, st in rows:
        if st == "excused":
            continue
        acc[sid][1] += 1
        if st in ("present", "late"):
            acc[sid][0] += 1
    return {sid: {"present": p, "total": t, "pct": round(100 * p / t, 1) if t else None} for sid, (p, t) in acc.items()}


def conducted_assessments(db: Session, offering_id: int) -> list[Assessment]:
    """An assessment counts as conducted once it has a date or at least one recorded score."""
    asmts = list(db.scalars(select(Assessment).where(Assessment.offering_id == offering_id).order_by(Assessment.id)))
    scored = set(db.scalars(select(AssessmentScore.assessment_id).where(
        AssessmentScore.assessment_id.in_([a.id for a in asmts]), AssessmentScore.score.is_not(None)))) if asmts else set()
    return [a for a in asmts if a.held_on is not None or a.id in scored]


def score_matrix(db: Session, offering_id: int) -> dict[int, dict[int, tuple[float | None, bool]]]:
    rows = db.execute(select(AssessmentScore.student_id, AssessmentScore.assessment_id, AssessmentScore.score, AssessmentScore.excused)
                      .join(Assessment, Assessment.id == AssessmentScore.assessment_id)
                      .where(Assessment.offering_id == offering_id)).all()
    m: dict[int, dict[int, tuple[float | None, bool]]] = defaultdict(dict)
    for sid, aid, sc, ex in rows:
        m[sid][aid] = (sc, ex)
    return m


def totals_for_offering(db: Session, offering_id: int, student_ids: list[int]) -> dict[int, float | None]:
    specs = [AssessmentSpec(a.id, a.max_marks, a.weight_pct) for a in conducted_assessments(db, offering_id)]
    m = score_matrix(db, offering_id)
    return {sid: weighted_total(specs, m.get(sid, {})) for sid in student_ids}


def enrolled_ids(db: Session, offering_id: int) -> list[int]:
    return list(db.scalars(select(Enrollment.student_id).where(Enrollment.offering_id == offering_id, Enrollment.status != "dropped")
                           .order_by(Enrollment.student_id)))


def published_grade(db: Session, offering_id: int, student_id: int) -> FinalGrade | None:
    return db.scalar(select(FinalGrade).where(FinalGrade.offering_id == offering_id, FinalGrade.student_id == student_id))


def latest_curve(db: Session, offering_id: int) -> GradingCurve | None:
    return db.scalar(select(GradingCurve).where(GradingCurve.offering_id == offering_id).order_by(GradingCurve.version.desc()))


def offering_label(o: Offering) -> dict:
    c: Course = o.course
    return {"offering_id": o.id, "code": c.code, "title": c.title, "credits": c.credits, "section": o.section,
            "term": o.term.code, "is_lab": c.is_lab, "department": c.department.code, "semester_level": c.semester_level,
            "topics": c.topics_json, "skills": c.skills_json}


def student_label(s: Student, cg: float | None = None) -> dict:
    return {"student_id": s.id, "name": s.user.name, "roll_no": s.roll_no, "department": s.department.code,
            "batch": s.batch.admission_year, "semester": s.current_semester, "cgpa": cg}
