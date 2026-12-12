"""Role and data isolation (BLUEPRINT §6): out-of-scope objects must 404, wrong roles must 403, anonymous must 401."""
from __future__ import annotations

import pytest
from sqlalchemy import select


@pytest.fixture(scope="module")
def ids(client):
    from app.db import SessionLocal
    from app.models import (Application, Enrollment, Faculty, FeeInvoice, FeePayment, Offering, Opportunity, Student,
                            TeachingAssignment, Term, User)
    with SessionLocal() as db:
        ananya = db.scalar(select(Faculty).join(User).where(User.name == "Ananya Rao"))
        riya = db.scalar(select(Student).where(Student.roll_no == "24CHE007"))
        term = db.scalar(select(Term).where(Term.is_current.is_(True)))
        mine = set(db.scalars(select(TeachingAssignment.offering_id).where(TeachingAssignment.faculty_id == ananya.id)))
        other_off = db.scalar(select(Offering.id).where(Offering.term_id == term.id, Offering.id.not_in(mine)))
        own_off = sorted(mine)[0]
        enrolled = set(db.scalars(select(Enrollment.student_id).where(Enrollment.offering_id == own_off)))
        outsider = db.scalar(select(Student.id).where(Student.id.not_in(enrolled)))
        riya_offs = set(db.scalars(select(Enrollment.offering_id).where(Enrollment.student_id == riya.id)))
        not_riya_off = db.scalar(select(Offering.id).where(Offering.id.not_in(riya_offs)))
        other_post = db.scalar(select(Opportunity.id).where(Opportunity.posted_by_role == "faculty", Opportunity.posted_by_id != ananya.id))
        corp_post = db.scalar(select(Opportunity.id).where(Opportunity.posted_by_role == "admin"))
        other_app = db.scalar(select(Application.id).where(Application.student_id != riya.id,
                                                           Application.opportunity_id.not_in(select(Opportunity.id).where(
                                                               Opportunity.posted_by_role == "faculty", Opportunity.posted_by_id == ananya.id))))
        other_pay = db.scalar(select(FeePayment.id).join(FeeInvoice).where(FeeInvoice.student_id != riya.id, FeePayment.status == "success"))
        return dict(own_off=own_off, other_off=other_off, outsider=outsider, member=sorted(enrolled)[0], not_riya_off=not_riya_off,
                    other_post=other_post, corp_post=corp_post, other_app=other_app, other_pay=other_pay)


def test_anonymous_is_401(client):
    for path in ("/api/auth/me", "/api/student/home", "/api/faculty/courses", "/api/admin/overview"):
        assert client.get(path).status_code == 401, path
    assert client.post("/api/copilot/chat", json={"message": "hi"}).status_code == 401


def test_wrong_role_is_403(student, faculty, admin):
    assert student.get("/api/faculty/courses").status_code == 403
    assert student.get("/api/admin/overview").status_code == 403
    assert faculty.get("/api/admin/overview").status_code == 403
    assert faculty.get("/api/student/home").status_code == 403
    assert admin.get("/api/student/home").status_code == 403
    assert admin.get("/api/faculty/courses").status_code == 403


def test_faculty_sees_only_assigned_courses(faculty, ids):
    codes = [c["offering_id"] for c in faculty.get("/api/faculty/courses").json()["courses"]]
    assert ids["own_off"] in codes and ids["other_off"] not in codes
    for path in ("", "/attendance", "/marks", "/grading", "/feedback", "/grades.csv"):
        assert faculty.get(f"/api/faculty/courses/{ids['other_off']}{path}").status_code == 404, path
    assert faculty.get(f"/api/faculty/courses/{ids['own_off']}").status_code == 200


def test_faculty_cannot_open_student_outside_course(faculty, ids):
    assert faculty.get(f"/api/faculty/courses/{ids['own_off']}/students/{ids['outsider']}").status_code == 404
    assert faculty.get(f"/api/faculty/courses/{ids['own_off']}/students/{ids['member']}").status_code == 200


def test_faculty_cannot_write_to_other_course(faculty, ids):
    r = faculty.post(f"/api/faculty/courses/{ids['other_off']}/attendance",
                     json={"session_date": "2026-12-01", "records": {}})
    assert r.status_code == 404
    assert faculty.post(f"/api/faculty/courses/{ids['other_off']}/attendance/qr").status_code == 404


def test_faculty_postings_scoped(faculty, ids):
    assert faculty.get(f"/api/faculty/postings/{ids['other_post']}/applicants").status_code == 404
    assert faculty.get(f"/api/faculty/postings/{ids['corp_post']}/applicants").status_code == 404
    assert faculty.patch(f"/api/faculty/applications/{ids['other_app']}", json={"status": "shortlisted"}).status_code == 404


def test_student_scoped(student, ids):
    assert student.post(f"/api/student/courses/{ids['not_riya_off']}/forecast").status_code == 404
    assert student.get(f"/api/student/fees/payments/{ids['other_pay']}/receipt.pdf").status_code == 404
    assert student.post(f"/api/student/applications/{ids['other_app']}/withdraw").status_code == 404
    assert student.post(f"/api/student/feedback/{ids['not_riya_off']}", json={"ratings": {}, "comment": ""}).status_code == 404


def test_admin_cannot_manage_campus_postings(admin, ids):
    r = admin.patch(f"/api/admin/opportunities/{ids['other_post']}", json={"status": "closed"})
    assert r.status_code == 403


def test_feedback_k_gate(faculty):
    courses = faculty.get("/api/faculty/courses").json()["courses"]
    small = [c for c in courses if c["feedback_responses"] < 5]
    assert small, "seed should include a course below the k threshold"
    fb = faculty.get(f"/api/faculty/courses/{small[0]['offering_id']}/feedback").json()
    assert fb["released"] is False and "comments" not in fb


def test_feedback_content_has_no_student_link():
    from app.models import CourseFeedback
    cols = {c.name for c in CourseFeedback.__table__.columns}
    assert not {"student_id", "user_id", "roll_no"} & cols


def test_copilot_faculty_context_is_scoped(faculty, ids):
    from app.authz.scope import Principal, resolve_scope
    from app.db import SessionLocal
    from app.services.copilot import context_for
    me = faculty.get("/api/auth/me").json()
    with SessionLocal() as db:
        scope = resolve_scope(db, Principal(user_id=me["user_id"], role="faculty", pid=me["profile_id"]))
        ctx = context_for(db, scope, None)
    assert ids["other_off"] not in {c["offering_id"] for c in ctx["courses"]}


def test_copilot_student_context_is_scoped(student):
    from app.authz.scope import Principal, resolve_scope
    from app.db import SessionLocal
    from app.services.copilot import context_for
    me = student.get("/api/auth/me").json()
    with SessionLocal() as db:
        scope = resolve_scope(db, Principal(user_id=me["user_id"], role="student", pid=me["profile_id"]))
        ctx = context_for(db, scope, {"label": "Home"})
    assert ctx["name"] == me["name"]
    text = str(ctx)
    from app.models import Student, User
    with SessionLocal() as db:
        others = [u.name for u in db.query(User).filter(User.role == "student", User.id != me["user_id"]).limit(40)]
    assert not any(o in text for o in others)


def test_copilot_rejects_invented_actions(student):
    r = student.post("/api/copilot/chat", json={"message": "open the admin audit page"}).json()
    assert r.get("action") is None or r["action"]["args"]["path"].startswith("/student")
