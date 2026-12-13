"""Professor portal: strictly course-scoped (BLUEPRINT §6, §7)."""
from __future__ import annotations

import csv
import io
import re
import secrets
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..authz.scope import NOT_FOUND, Scope, require_offering, require_posting, require_role
from ..db import get_db
from ..models import (Assessment, AssessmentScore, AttendanceRecord, AttendanceSession, CourseFeedback, Faculty, FinalGrade,
                      GradingCurve, Offering, Opportunity, Student)
from ..services import academics as A
from ..services import feedback as FB
from ..services import grading as G
from ..services import opportunities as OP
from ..services.audit import audit
from ..services.students import class_means, course_features, forecast, offering_ctx, offering_forecasts

router = APIRouter(prefix="/api/faculty", tags=["faculty"])
fac = require_role("faculty")


def _offering(db: Session, scope: Scope, oid: int) -> Offering:
    require_offering(scope, oid)
    o = db.get(Offering, oid)
    if o is None:
        raise NOT_FOUND
    return o


def _roster(db: Session, o: Offering) -> list[Student]:
    ids = A.enrolled_ids(db, o.id)
    return list(db.scalars(select(Student).where(Student.id.in_(ids)).order_by(Student.roll_no)))


# ------------------------------------------------------------------ courses
@router.get("/courses")
def courses(scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    term = A.current_term(db)
    out = []
    for oid in sorted(scope.offering_ids):
        o = db.get(Offering, oid)
        if o.term_id != term.id:
            continue
        roster = _roster(db, o)
        att = A.attendance_map(db, o.id)
        bands = {"at_risk": 0, "watch": 0, "on_track": 0}
        for f in offering_forecasts(db, o).values():
            if f:
                bands[f["band"]] += 1
        pcts = [v["pct"] for v in att.values() if v["pct"] is not None]
        n_fb = db.scalar(select(func.count()).select_from(CourseFeedback).where(CourseFeedback.offering_id == o.id))
        curve = A.latest_curve(db, o.id)
        out.append({**A.offering_label(o), "students": len(roster), "avg_attendance": round(sum(pcts) / len(pcts), 1) if pcts else None,
                    "bands": bands, "feedback_responses": n_fb, "grades_published": bool(curve and curve.status == "published"),
                    "sessions": db.scalar(select(func.count()).select_from(AttendanceSession).where(AttendanceSession.offering_id == o.id))})
    f = db.get(Faculty, scope.principal.pid)
    return {"faculty": {"name": f.user.name, "designation": f.designation, "department": f.department.name, "lab": f.lab},
            "term": term.code, "courses": out}


@router.get("/courses/{oid}")
def course_detail(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    roster = _roster(db, o)
    cg = A.cgpa_map(db, [s.id for s in roster])
    att = A.attendance_map(db, o.id)
    totals = A.totals_for_offering(db, o.id, [s.id for s in roster])
    octx = offering_ctx(db, o)
    means = class_means(db, o, octx)
    fmap = offering_forecasts(db, o)
    rows = []
    for s in roster:
        f = fmap.get(s.id)
        fg = A.published_grade(db, o.id, s.id)
        rows.append({**A.student_label(s, cg.get(s.id)), "attendance_pct": att.get(s.id, {}).get("pct"), "grade": fg.grade_label if fg else None,
                     "total_so_far": totals.get(s.id), "forecast": f["predicted_pct"] if f else None, "band": f["band"] if f else None,
                     "factors": f["factors"] if f else [], "model_version": f["model_version"] if f else None})
    order = {"at_risk": 0, "watch": 1, "on_track": 2, None: 3}
    rows.sort(key=lambda r: (order[r["band"]], r["forecast"] or 0))
    conducted = A.conducted_assessments(db, o.id)
    return {"course": A.offering_label(o), "students": rows, "class_means": {k: round(v, 1) for k, v in means.items()},
            "assessments_conducted": len(conducted),
            "assessments_total": db.scalar(select(func.count()).select_from(Assessment).where(Assessment.offering_id == o.id))}


@router.get("/courses/{oid}/students/{sid}")
def course_student(oid: int, sid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    if sid not in A.enrolled_ids(db, o.id):
        raise NOT_FOUND
    s = db.get(Student, sid)
    m = A.score_matrix(db, o.id).get(sid, {})
    asm = [{"assessment_id": a.id, "name": a.name, "max_marks": a.max_marks, "weight_pct": a.weight_pct,
            "held_on": a.held_on.isoformat() if a.held_on else None, "score": m.get(a.id, (None, False))[0],
            "excused": m.get(a.id, (None, False))[1]} for a in db.scalars(select(Assessment).where(Assessment.offering_id == o.id).order_by(Assessment.id))]
    recs = db.execute(select(AttendanceSession.session_date, AttendanceRecord.status).join(AttendanceRecord)
                      .where(AttendanceSession.offering_id == o.id, AttendanceRecord.student_id == sid)
                      .order_by(AttendanceSession.session_date)).all()
    f = forecast(db, s, o, class_means(db, o))
    return {"student": A.student_label(s, A.cgpa(db, sid)), "course": A.offering_label(o), "assessments": asm,
            "attendance": [{"date": d.isoformat(), "status": st} for d, st in recs], "forecast": f,
            "features": course_features(db, s, o)}


# ------------------------------------------------------------------ attendance
class AttendanceIn(BaseModel):
    session_date: date
    slot: int = 1
    records: dict[int, str]  # student_id -> present|absent|late|excused


@router.get("/courses/{oid}/attendance")
def attendance(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    roster = _roster(db, o)
    sessions = list(db.scalars(select(AttendanceSession).where(AttendanceSession.offering_id == o.id)
                               .order_by(AttendanceSession.session_date.desc(), AttendanceSession.slot.desc())))
    recs = db.execute(select(AttendanceRecord.session_id, AttendanceRecord.student_id, AttendanceRecord.status)
                      .join(AttendanceSession).where(AttendanceSession.offering_id == o.id)).all()
    grid: dict[int, dict[int, str]] = {}
    for sess, sid, st in recs:
        grid.setdefault(sess, {})[sid] = st
    att = A.attendance_map(db, o.id)
    return {"course": A.offering_label(o),
            "students": [{**A.student_label(s), "pct": att.get(s.id, {}).get("pct")} for s in roster],
            "sessions": [{"session_id": x.id, "date": x.session_date.isoformat(), "slot": x.slot, "method": x.method,
                          "qr_active": bool(x.qr_code), "records": grid.get(x.id, {})} for x in sessions]}


def _save_session(db: Session, scope: Scope, o: Offering, d: date, slot: int, records: dict[int, str], method: str) -> int:
    allowed = set(A.enrolled_ids(db, o.id))
    bad = [sid for sid in records if sid not in allowed]
    if bad:
        raise HTTPException(400, f"{len(bad)} student(s) are not enrolled in this course")
    if any(v not in ("present", "absent", "late", "excused") for v in records.values()):
        raise HTTPException(400, "Status must be present, absent, late or excused")
    if d > date.today():
        raise HTTPException(400, "Attendance cannot be marked for a future date")
    sess = db.scalar(select(AttendanceSession).where(AttendanceSession.offering_id == o.id, AttendanceSession.session_date == d,
                                                     AttendanceSession.slot == slot))
    if sess is None:
        sess = AttendanceSession(offering_id=o.id, session_date=d, slot=slot, method=method, created_by=scope.principal.user_id)
        db.add(sess)
        db.flush()
    else:
        db.execute(delete(AttendanceRecord).where(AttendanceRecord.session_id == sess.id,
                                                  AttendanceRecord.student_id.in_(list(records))))
    for sid in allowed:
        st = records.get(sid)
        if st is None and method == "manual":
            st = "absent"
        if st:
            db.add(AttendanceRecord(session_id=sess.id, student_id=sid, status=st))
    audit(db, scope, "attendance.save", "offering", o.id, date=d.isoformat(), method=method, n=len(records))
    db.commit()
    return sess.id


@router.post("/courses/{oid}/attendance")
def save_attendance(oid: int, body: AttendanceIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    return {"session_id": _save_session(db, scope, o, body.session_date, body.slot, body.records, "manual")}


@router.post("/courses/{oid}/attendance/csv")
async def attendance_csv(oid: int, session_date: date, slot: int = 1, file: UploadFile = File(...),
                         scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    raw = (await file.read(200_000)).decode("utf-8-sig", errors="ignore")
    by_roll = {s.roll_no.upper(): s.id for s in _roster(db, o)}
    records, unknown = {}, []
    for row in csv.reader(io.StringIO(raw)):
        if len(row) < 2 or row[0].strip().lower() in ("roll", "roll_no", "roll no"):
            continue
        roll, st = row[0].strip().upper(), row[1].strip().lower()
        st = {"p": "present", "a": "absent", "l": "late", "e": "excused"}.get(st, st)
        if roll in by_roll:
            records[by_roll[roll]] = st
        else:
            unknown.append(roll)
    if not records:
        raise HTTPException(400, "No matching roll numbers found. Expected columns: roll_no,status")
    sid = _save_session(db, scope, o, session_date, slot, records, "csv")
    return {"session_id": sid, "matched": len(records), "unknown_rolls": unknown[:20]}


@router.post("/courses/{oid}/attendance/qr")
def start_qr(oid: int, slot: int = 1, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    today = date.today()
    sess = db.scalar(select(AttendanceSession).where(AttendanceSession.offering_id == o.id, AttendanceSession.session_date == today,
                                                     AttendanceSession.slot == slot))
    if sess is None:
        sess = AttendanceSession(offering_id=o.id, session_date=today, slot=slot, method="qr", created_by=scope.principal.user_id)
        db.add(sess)
    code = f"{secrets.randbelow(10**6):06d}"
    expires = datetime.now() + timedelta(minutes=5)
    sess.qr_code = f"{code}|{expires.isoformat(timespec='seconds')}"
    sess.method = "qr"
    audit(db, scope, "attendance.qr_start", "offering", o.id)
    db.commit()
    return {"session_id": sess.id, "code": code, "expires_at": expires.isoformat(timespec="seconds")}


@router.post("/courses/{oid}/attendance/qr/{session_id}/close")
def close_qr(oid: int, session_id: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    sess = db.get(AttendanceSession, session_id)
    if sess is None or sess.offering_id != o.id:
        raise NOT_FOUND
    sess.qr_code = None
    present = set(db.scalars(select(AttendanceRecord.student_id).where(AttendanceRecord.session_id == sess.id)))
    for sid in A.enrolled_ids(db, o.id):
        if sid not in present:
            db.add(AttendanceRecord(session_id=sess.id, student_id=sid, status="absent"))
    db.commit()
    return {"session_id": sess.id, "present": len(present), "absent": len(A.enrolled_ids(db, o.id)) - len(present)}


# ------------------------------------------------------------------ marks
@router.get("/courses/{oid}/marks")
def marks(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    roster = _roster(db, o)
    asmts = list(db.scalars(select(Assessment).where(Assessment.offering_id == o.id).order_by(Assessment.id)))
    m = A.score_matrix(db, o.id)
    totals = A.totals_for_offering(db, o.id, [s.id for s in roster])
    return {"course": A.offering_label(o),
            "assessments": [{"assessment_id": a.id, "name": a.name, "type": a.type, "max_marks": a.max_marks,
                             "weight_pct": a.weight_pct, "held_on": a.held_on.isoformat() if a.held_on else None} for a in asmts],
            "rows": [{**A.student_label(s), "scores": {a.id: {"score": m.get(s.id, {}).get(a.id, (None, False))[0],
                                                               "excused": m.get(s.id, {}).get(a.id, (None, False))[1]} for a in asmts},
                      "total": totals.get(s.id)} for s in roster]}


class ScoreIn(BaseModel):
    student_id: int | None = None
    roll_no: str | None = None
    score: float | None = None
    excused: bool = False


class ScoresIn(BaseModel):
    scores: list[ScoreIn] = Field(max_length=500)
    held_on: date | None = None


@router.put("/courses/{oid}/assessments/{aid}/scores")
def save_scores(oid: int, aid: int, body: ScoresIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    a = db.get(Assessment, aid)
    if a is None or a.offering_id != o.id:
        raise NOT_FOUND
    curve = A.latest_curve(db, o.id)
    if curve and curve.status == "published":
        raise HTTPException(409, "Grades are published. Unpublish first to change marks.")
    roster = {s.id: s for s in _roster(db, o)}
    by_roll = {s.roll_no.upper(): sid for sid, s in roster.items()}
    saved, errors = 0, []
    for row in body.scores:
        sid = row.student_id if row.student_id in roster else by_roll.get((row.roll_no or "").strip().upper())
        if sid is None:
            errors.append(f"{row.roll_no or row.student_id}: not in this course")
            continue
        if row.score is not None and not (0 <= row.score <= a.max_marks):
            errors.append(f"{roster[sid].roll_no}: score must be 0–{a.max_marks:g}")
            continue
        cur = db.scalar(select(AssessmentScore).where(AssessmentScore.assessment_id == a.id, AssessmentScore.student_id == sid))
        if cur is None:
            cur = AssessmentScore(assessment_id=a.id, student_id=sid)
            db.add(cur)
        cur.score, cur.excused = row.score, row.excused
        saved += 1
    if saved and a.held_on is None:
        a.held_on = body.held_on or date.today()
    audit(db, scope, "marks.save", "assessment", a.id, saved=saved)
    db.commit()
    return {"saved": saved, "errors": errors}


class AssessmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    type: str = Field("quiz", pattern="^(quiz|assignment|lab|midsem|endsem|project)$")
    max_marks: float = Field(gt=0, le=500)
    weight_pct: float = Field(gt=0, le=100)


def _locked(db: Session, o: Offering) -> None:
    curve = A.latest_curve(db, o.id)
    if curve and curve.status == "published":
        raise HTTPException(409, "Grades are published. Unpublish first to change assessments.")


def _weight_note(db: Session, o: Offering) -> dict:
    total = db.scalar(select(func.coalesce(func.sum(Assessment.weight_pct), 0)).where(Assessment.offering_id == o.id))
    return {"weight_total": round(total, 2), "weights_ok": abs(total - 100) < 0.01}


@router.post("/courses/{oid}/assessments")
def add_assessment(oid: int, body: AssessmentIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    _locked(db, o)
    a = Assessment(offering_id=o.id, name=body.name.strip(), type=body.type, max_marks=body.max_marks, weight_pct=body.weight_pct)
    db.add(a)
    db.flush()
    audit(db, scope, "assessment.create", "offering", o.id, name=a.name)
    db.commit()
    return {"assessment_id": a.id, **_weight_note(db, o)}


@router.patch("/courses/{oid}/assessments/{aid}")
def edit_assessment(oid: int, aid: int, body: AssessmentIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    _locked(db, o)
    a = db.get(Assessment, aid)
    if a is None or a.offering_id != o.id:
        raise NOT_FOUND
    top = db.scalar(select(func.max(AssessmentScore.score)).where(AssessmentScore.assessment_id == a.id))
    if top is not None and body.max_marks < top:
        raise HTTPException(400, f"Max marks can't be below the highest recorded score ({top:g})")
    a.name, a.type, a.max_marks, a.weight_pct = body.name.strip(), body.type, body.max_marks, body.weight_pct
    audit(db, scope, "assessment.update", "assessment", a.id)
    db.commit()
    return {"assessment_id": a.id, **_weight_note(db, o)}


@router.delete("/courses/{oid}/assessments/{aid}")
def delete_assessment(oid: int, aid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    _locked(db, o)
    a = db.get(Assessment, aid)
    if a is None or a.offering_id != o.id:
        raise NOT_FOUND
    if db.scalar(select(func.count()).select_from(AssessmentScore).where(AssessmentScore.assessment_id == a.id, AssessmentScore.score.is_not(None))):
        raise HTTPException(409, "This assessment already has marks; clear them before deleting it")
    db.execute(delete(AssessmentScore).where(AssessmentScore.assessment_id == a.id))
    db.delete(a)
    audit(db, scope, "assessment.delete", "offering", o.id)
    db.commit()
    return _weight_note(db, o)


class PasteIn(BaseModel):
    text: str = Field(max_length=50_000)


@router.post("/courses/{oid}/assessments/{aid}/parse")
def parse_paste(oid: int, aid: int, body: PasteIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    """Preview pasted marks (from Excel/Sheets: roll<TAB>score, or CSV). Nothing is saved until PUT .../scores."""
    o = _offering(db, scope, oid)
    a = db.get(Assessment, aid)
    if a is None or a.offering_id != o.id:
        raise NOT_FOUND
    roster = {s.roll_no.upper(): s for s in _roster(db, o)}
    rows, problems = [], []
    for i, line in enumerate(body.text.splitlines(), 1):
        parts = [p.strip() for p in re.split(r"[\t,;]+", line.strip()) if p.strip()]
        if len(parts) < 2 or parts[0].lower().startswith("roll"):
            continue
        roll, val = parts[0].upper(), parts[-1]
        s = roster.get(roll)
        if s is None:
            problems.append({"line": i, "roll_no": roll, "issue": "Roll number not in this course"})
            continue
        if val.upper() in ("EX", "EXCUSED"):
            rows.append({"student_id": s.id, "roll_no": s.roll_no, "name": s.user.name, "score": None, "excused": True})
            continue
        if val.upper() in ("AB", "ABSENT", "-"):
            rows.append({"student_id": s.id, "roll_no": s.roll_no, "name": s.user.name, "score": None, "excused": False})
            continue
        try:
            sc = float(val)
        except ValueError:
            problems.append({"line": i, "roll_no": roll, "issue": f"'{val}' is not a number"})
            continue
        if not 0 <= sc <= a.max_marks:
            problems.append({"line": i, "roll_no": roll, "issue": f"{sc:g} is outside 0–{a.max_marks:g}"})
            continue
        rows.append({"student_id": s.id, "roll_no": s.roll_no, "name": s.user.name, "score": sc, "excused": False})
    missing = sorted(set(roster) - {r["roll_no"].upper() for r in rows} - {p["roll_no"] for p in problems})
    return {"assessment": {"assessment_id": a.id, "name": a.name, "max_marks": a.max_marks}, "rows": rows,
            "problems": problems, "missing_rolls": missing}


# ------------------------------------------------------------------ grading
class CurveIn(BaseModel):
    bands: list[dict] = Field(default_factory=lambda: G.DEFAULT_BANDS)
    abs_fail_pct: float = Field(35.0, ge=0, le=60)


def _grading_state(db: Session, o: Offering, bands: list[dict], fail: float) -> dict:
    roster = _roster(db, o)
    totals = {k: v for k, v in A.totals_for_offering(db, o.id, [s.id for s in roster]).items() if v is not None}
    grades = G.assign_grades(totals, bands, fail)
    hist = [0] * 10
    for t in totals.values():
        hist[min(9, int(t // 10))] += 1
    by_id = {s.id: s for s in roster}
    rows = sorted(({**A.student_label(by_id[sid]), **g} for sid, g in grades.items()), key=lambda r: -r["total_pct"])
    asm_total = db.scalar(select(func.count()).select_from(Assessment).where(Assessment.offering_id == o.id))
    return {"rows": rows, "distribution": G.distribution(grades), "histogram": [{"bin": f"{i * 10}–{i * 10 + 10}", "count": c}
                                                                                       for i, c in enumerate(hist)],
            "stats": {"n": len(totals), "mean": round(sum(totals.values()) / len(totals), 1) if totals else None,
                      "max": max(totals.values(), default=None), "min": min(totals.values(), default=None)},
            "complete": len(A.conducted_assessments(db, o.id)) == asm_total}


def _check_bands(bands: list[dict]) -> None:
    try:
        G.validate_bands(bands)
    except (ValueError, KeyError, TypeError) as e:
        raise HTTPException(400, str(e) if isinstance(e, ValueError) else "Each band needs top_pct, grade_label and grade_point")


@router.get("/courses/{oid}/grading")
def grading(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    curve = A.latest_curve(db, o.id)
    bands = curve.bands_json if curve else G.DEFAULT_BANDS
    fail = curve.abs_fail_pct if curve else 35.0
    return {"course": A.offering_label(o), "curve": {"bands": bands, "abs_fail_pct": fail, "status": curve.status if curve else "draft",
                                                     "version": curve.version if curve else 0,
                                                     "published_at": curve.published_at.isoformat() if curve and curve.published_at else None},
            **_grading_state(db, o, bands, fail)}


@router.post("/courses/{oid}/grading/preview")
def grading_preview(oid: int, body: CurveIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    _check_bands(body.bands)
    return _grading_state(db, o, body.bands, body.abs_fail_pct)


@router.post("/courses/{oid}/grading/publish")
def publish(oid: int, body: CurveIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    _check_bands(body.bands)
    state = _grading_state(db, o, body.bands, body.abs_fail_pct)
    if not state["complete"]:
        raise HTTPException(409, "Enter marks for every assessment (including the end-sem) before publishing.")
    prev = A.latest_curve(db, o.id)
    curve = GradingCurve(offering_id=o.id, version=(prev.version + 1) if prev else 1, bands_json=body.bands,
                         abs_fail_pct=body.abs_fail_pct, status="published", created_by=scope.principal.user_id,
                         published_at=datetime.now())
    db.add(curve)
    db.flush()
    db.execute(delete(FinalGrade).where(FinalGrade.offering_id == o.id))
    for r in state["rows"]:
        s = db.get(Student, r["student_id"])
        f = course_features(db, s, o)
        db.add(FinalGrade(offering_id=o.id, student_id=s.id, curve_id=curve.id, total_pct=r["total_pct"], rank_in_class=r["rank"],
                          grade_label=r["grade_label"], grade_point=r["grade_point"], attendance_pct=f["attendance_pct"],
                          early_pct=f["early_pct"], internal_pct=f["internal_pct"], prep_level=f["prep_level"], prior_cgpa=f["prior_cgpa"]))
    audit(db, scope, "grades.publish", "offering", o.id, version=curve.version)
    db.commit()
    return {"published": True, "version": curve.version, "n": len(state["rows"]), "distribution": state["distribution"]}


@router.post("/courses/{oid}/grading/unpublish")
def unpublish(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    curve = A.latest_curve(db, o.id)
    if not curve or curve.status != "published":
        raise HTTPException(400, "Nothing is published")
    curve.status = "draft"
    db.execute(delete(FinalGrade).where(FinalGrade.offering_id == o.id))
    audit(db, scope, "grades.unpublish", "offering", o.id)
    db.commit()
    return {"published": False}


@router.get("/courses/{oid}/grades.csv")
def grades_csv(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> Response:
    o = _offering(db, scope, oid)
    curve = A.latest_curve(db, o.id)
    st = _grading_state(db, o, curve.bands_json if curve else G.DEFAULT_BANDS, curve.abs_fail_pct if curve else 35.0)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["roll_no", "name", "total_pct", "rank", "grade", "grade_point"])
    for r in st["rows"]:
        w.writerow([r["roll_no"], r["name"], r["total_pct"], r["rank"] or "", r["grade_label"], r["grade_point"]])
    name = f"{o.course.code}_{o.term.code}_grades.csv"
    return Response(buf.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/courses/{oid}/grades.pdf")
def grades_pdf(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> Response:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    from ..seed.catalog import INSTITUTE
    o = _offering(db, scope, oid)
    curve = A.latest_curve(db, o.id)
    st = _grading_state(db, o, curve.bands_json if curve else G.DEFAULT_BANDS, curve.abs_fail_pct if curve else 35.0)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 20 * mm

    def header() -> None:
        nonlocal y
        c.setFont("Helvetica-Bold", 13)
        c.drawString(18 * mm, y, INSTITUTE)
        y -= 7 * mm
        c.setFont("Helvetica", 10)
        status = "PUBLISHED" if curve and curve.status == "published" else "DRAFT — NOT PUBLISHED"
        c.drawString(18 * mm, y, f"{o.course.code} {o.course.title} · {o.term.code} · Grade sheet ({status})")
        y -= 9 * mm
        c.setFont("Helvetica-Bold", 9)
        for x, t in zip((18, 45, 110, 135, 152, 170), ("Roll no", "Name", "Total %", "Rank", "Grade", "GP")):
            c.drawString(x * mm, y, t)
        y -= 6 * mm
        c.setFont("Helvetica", 9)

    header()
    for r in st["rows"]:
        if y < 20 * mm:
            c.showPage()
            y = h - 20 * mm
            header()
        for x, t in zip((18, 45, 110, 135, 152, 170), (r["roll_no"], r["name"], f"{r['total_pct']:.1f}", r["rank"] or "-",
                                                         r["grade_label"], f"{r['grade_point']:g}")):
            c.drawString(x * mm, y, str(t))
        y -= 5.5 * mm
    c.showPage()
    c.save()
    name = f"{o.course.code}_{o.term.code}_grades.pdf"
    return Response(buf.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{name}"'})


# ------------------------------------------------------------------ feedback
@router.get("/courses/{oid}/feedback")
def course_feedback(oid: int, regenerate: bool = False, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    return {"course": A.offering_label(o), **FB.view(db, o, regenerate)}


# ------------------------------------------------------------------ research postings
class PostingIn(BaseModel):
    type: str = Field(pattern="^(campus_research|campus_lab|campus_ta)$")
    title: str = Field(min_length=5, max_length=120)
    description: str = Field(min_length=20, max_length=3000)
    eligible_departments: list[str] = Field(default_factory=list)
    eligible_batches: list[int] = Field(default_factory=list)
    min_cgpa: float = Field(0, ge=0, le=10)
    skills_required: list[str] = Field(default_factory=list, max_length=12)
    stipend_or_ctc: str = "Unpaid"
    credit_option: bool = False
    location: str = "On campus"
    mode: str = Field("onsite", pattern="^(onsite|remote|hybrid)$")
    deadline: date


@router.get("/postings")
def postings(scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(select(Opportunity).where(Opportunity.id.in_(scope.posting_ids or {-1})).order_by(Opportunity.deadline.desc())).all()
    out = []
    for p in rows:
        apps = OP.applicants(db, p)
        counts: dict[str, int] = {}
        for a in apps:
            counts[a["status"]] = counts.get(a["status"], 0) + 1
        out.append(OP.opp_dict(db, p, {"applicants": len(apps), "status_counts": counts}))
    return {"postings": out}


@router.post("/postings")
def create_posting(body: PostingIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    f = db.get(Faculty, scope.principal.pid)
    if body.deadline < date.today():
        raise HTTPException(400, "Deadline must be in the future")
    o = Opportunity(type=body.type, title=body.title.strip(), description=body.description.strip(),
                    organisation=f.lab or f"{f.department.name} Department", posted_by_role="faculty", posted_by_id=f.id,
                    department_id=f.department_id, eligible_departments_json=body.eligible_departments,
                    eligible_batches_json=body.eligible_batches, min_cgpa=body.min_cgpa, skills_required_json=body.skills_required,
                    stipend_or_ctc=body.stipend_or_ctc, credit_option=body.credit_option, location=body.location, mode=body.mode,
                    deadline=body.deadline, status="open", verified=True)
    db.add(o)
    db.flush()
    audit(db, scope, "opportunity.create", "opportunity", o.id)
    db.commit()
    return OP.opp_dict(db, o)


class PostingStatusIn(BaseModel):
    status: str = Field(pattern="^(open|closed)$")


@router.patch("/postings/{pid}")
def posting_status(pid: int, body: PostingStatusIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = require_posting(scope, db.get(Opportunity, pid))
    o.status = body.status
    audit(db, scope, "opportunity.status", "opportunity", o.id, status=body.status)
    db.commit()
    return OP.opp_dict(db, o)


@router.get("/postings/{pid}/applicants")
def posting_applicants(pid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = require_posting(scope, db.get(Opportunity, pid))
    return {"opportunity": OP.opp_dict(db, o), "applicants": OP.applicants(db, o)}


class AppStatusIn(BaseModel):
    status: str
    note: str = ""


@router.patch("/applications/{app_id}")
def application_status(app_id: int, body: AppStatusIn, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    a = OP.set_status(db, scope, app_id, body.status, body.note)
    return {"application_id": a.id, "status": a.status}


# ------------------------------------------------------------------ study materials
from fastapi import Form  # noqa: E402

from ..models import CourseMaterial, MaterialChunk  # noqa: E402
from ..services.retrieval import extract_upload, index_material  # noqa: E402

MAT_KINDS = ("lecture", "tutorial", "practice", "pyq", "reference", "lab")


def _mat(m: CourseMaterial) -> dict:
    return {"id": m.id, "kind": m.kind, "title": m.title, "description": m.description, "week": m.week, "filename": m.filename,
            "words": len(m.text.split()), "added": m.created_at.isoformat() if m.created_at else None}


@router.get("/courses/{oid}/materials")
def list_materials(oid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    rows = db.scalars(select(CourseMaterial).where(CourseMaterial.course_id == o.course_id)
                      .order_by(CourseMaterial.week.is_(None), CourseMaterial.week, CourseMaterial.id))
    return {"course": A.offering_label(o), "materials": [_mat(m) for m in rows], "kinds": MAT_KINDS}


@router.post("/courses/{oid}/materials")
async def add_material(oid: int, title: str = Form(..., min_length=3, max_length=160), kind: str = Form("lecture"),
                       description: str = Form("", max_length=500), week: int | None = Form(None), text: str = Form(""),
                       file: UploadFile | None = File(None), scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    if kind not in MAT_KINDS:
        raise HTTPException(400, "Unknown material type")
    if week is not None and not 1 <= week <= 16:
        raise HTTPException(400, "Week must be between 1 and 16")
    filename = ""
    if file is not None and file.filename:
        body = extract_upload(file.filename, await file.read())
        filename = file.filename[-160:]
    elif len(text.strip()) >= 40:
        body = text.strip()
        filename = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60] + ".md"
    else:
        raise HTTPException(400, "Attach a file or write at least a few lines of notes")
    if not body.lstrip().startswith("#"):
        body = f"# {title}\n\n{body}"
    m = CourseMaterial(course_id=o.course_id, offering_id=o.id, kind=kind, title=title.strip(), description=description.strip(),
                       week=week, filename=filename, text=body, uploaded_by=scope.principal.pid)
    db.add(m)
    db.flush()
    chunks = index_material(db, m)
    audit(db, scope, "material.add", "material", m.id, course=o.course.code, chunks=chunks)
    db.commit()
    return {**_mat(m), "sections_indexed": chunks}


class MaterialPatch(BaseModel):
    title: str | None = Field(None, min_length=3, max_length=160)
    description: str | None = Field(None, max_length=500)
    kind: str | None = None
    week: int | None = Field(None, ge=1, le=16)


@router.patch("/courses/{oid}/materials/{mid}")
def edit_material(oid: int, mid: int, body: MaterialPatch, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    m = db.get(CourseMaterial, mid)
    if m is None or m.course_id != o.course_id:
        raise NOT_FOUND
    if body.kind is not None and body.kind not in MAT_KINDS:
        raise HTTPException(400, "Unknown material type")
    for k in ("title", "description", "kind", "week"):
        v = getattr(body, k)
        if v is not None:
            setattr(m, k, v)
    db.commit()
    return _mat(m)


@router.get("/courses/{oid}/materials/{mid}")
def read_material(oid: int, mid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    m = db.get(CourseMaterial, mid)
    if m is None or m.course_id != o.course_id:
        raise NOT_FOUND
    return {**_mat(m), "text": m.text}


@router.delete("/courses/{oid}/materials/{mid}")
def delete_material(oid: int, mid: int, scope: Scope = Depends(fac), db: Session = Depends(get_db)) -> dict:
    o = _offering(db, scope, oid)
    m = db.get(CourseMaterial, mid)
    if m is None or m.course_id != o.course_id:
        raise NOT_FOUND
    db.execute(delete(MaterialChunk).where(MaterialChunk.material_id == m.id))
    db.delete(m)
    audit(db, scope, "material.delete", "material", mid, course=o.course.code)
    db.commit()
    return {"ok": True}
