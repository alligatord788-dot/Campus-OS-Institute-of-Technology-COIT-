"""Public institute site, portal sign-in, course pages, study materials and chat, campus score and new admin tools."""
from __future__ import annotations

from fastapi.testclient import TestClient


def test_public_site(client):
    inst = client.get("/api/public/institute").json()
    assert inst["profile"]["name"] and inst["news"] and inst["upcoming"]
    cal = client.get("/api/public/calendar?year=2026-27").json()
    assert {s["name"] for s in cal["semesters"]} >= {"Semester I", "Semester II"}
    assert any(e["kind"] == "holiday" for s in cal["semesters"] for e in s["events"])
    assert client.get("/api/public/news?category=sports").json()["news"]
    res = client.get("/api/public/admissions/campus?rank=7000&category=OPEN").json()
    assert len(res["programs"]) == 4 and all(len(p["history"]) == 3 for p in res["programs"])
    assert client.get("/api/public/admissions/campus?rank=0").status_code == 422


def test_portal_sign_in_any_email_in_demo_mode(client):
    c = TestClient(client.app)
    assert c.post("/api/auth/sign-in/student", json={"role": "student", "email": "not-an-email", "password": "x"}).status_code == 400
    me = c.post("/api/auth/sign-in/faculty", json={"role": "faculty", "email": "someone@gmail.com", "password": "anything"}).json()
    assert me["role"] == "faculty"
    assert c.get("/api/faculty/courses").status_code == 200
    assert c.get("/api/student/home").status_code == 403


def test_course_page_registered_and_not(student):
    cp = student.get("/api/student/courses/chl501").json()
    assert cp["registered"] and cp["materials"] and cp["catalog"]["prerequisites"]
    assert any(a["analysis"] for a in cp["assessments"])
    other = student.get("/api/student/courses/COL301").json()
    assert other["registered"] is False and "attendance" not in other and other["catalog"]["description"]
    assert student.get("/api/student/courses/XYZ999").status_code == 404
    # materials of a course the student is not registered in stay closed
    mid = student.get("/api/student/courses/CHL501").json()["materials"][0]["id"]
    assert student.get(f"/api/student/courses/COL301/materials/{mid}").status_code == 404
    assert student.get(f"/api/student/courses/CHL501/materials/{mid}").json()["text"]


def test_question_review_adds_up(student):
    cp = student.get("/api/student/courses/CHL502").json()
    a = next(x for x in cp["assessments"] if x["analysis"])
    r = student.get(f"/api/student/assessments/{a['id']}").json()
    assert abs(sum(q["scored"] for q in r["questions"]) - r["assessment"]["score"]) < 0.11
    assert all(0 <= q["scored"] <= q["max_marks"] for q in r["questions"])
    assert all(q["model_answer"] for q in r["questions"])


def test_study_chat_cites_materials_and_is_private(client, student):
    t = student.post("/api/student/study/threads", json={"scope": "course", "ref": "CHL501"}).json()
    m = student.post(f"/api/student/study/threads/{t['id']}/messages", json={"text": "How do I find the LMTD of a counter-flow exchanger?"}).json()
    assert m["reply"]["mode"] == "materials" and m["reply"]["sources"][0]["kind"] == "material"
    assert student.get(f"/api/student/study/threads/{t['id']}").json()["messages"][-1]["role"] == "assistant"
    assert student.post("/api/student/study/threads", json={"scope": "course", "ref": "COL301"}).status_code == 403
    other = TestClient(client.app)
    other.post("/api/auth/sign-in/faculty", json={"role": "faculty", "email": "f@example.com", "password": "x"})
    assert other.get(f"/api/student/study/threads/{t['id']}").status_code == 403


def test_faculty_materials_are_scoped(client, faculty):
    courses = faculty.get("/api/faculty/courses").json()["courses"]
    oid = next(c["offering_id"] for c in courses if c["code"] == "CHL501")
    r = faculty.post(f"/api/faculty/courses/{oid}/materials", data={"title": "Fins and extended surfaces", "kind": "lecture",
                     "text": "## Fin efficiency\nFin efficiency compares actual heat transfer with the ideal fin at base temperature throughout."})
    assert r.status_code == 200 and r.json()["sections_indexed"] >= 1
    mid = r.json()["id"]
    assert faculty.post(f"/api/faculty/courses/{oid}/materials", data={"title": "Too short", "text": "tiny"}).status_code == 400
    assert faculty.get("/api/faculty/courses/1/materials").status_code == 404  # not her course
    assert faculty.delete(f"/api/faculty/courses/{oid}/materials/{mid}").json()["ok"]


def test_campus_score_and_claims(student, admin):
    p = student.get("/api/student/progress").json()
    assert 0 <= p["me"]["score"] <= 1000 and set(p["me"]["areas"]) == {"academic", "technical", "sports", "cultural", "leadership"}
    assert p["rules"]["weights"][0]["area"] == "academic" and p["rules"]["weights"][0]["weight"] == 40
    lb = student.get("/api/student/leaderboard?area=sports&department_id=1").json()
    assert lb["rows"] and len({r["department"] for r in lb["rows"]}) > 1  # department filter ignored outside academics
    acad = student.get(f"/api/student/leaderboard?area=academic&department_id={p['my_department_id']}").json()
    assert len({r["department"] for r in acad["rows"]}) == 1
    c = student.post("/api/student/activities", json={"category": "sports", "title": "Basketball", "level": "inter_institute", "result": "gold",
                                                      "occurred_on": "2026-11-28", "evidence": "Result sheet IISM-2026-114"}).json()
    assert c["points"] == 40 and c["status"] == "pending"
    assert admin.post(f"/api/admin/activities/{c['id']}/decide", json={"decision": "verified"}).json()["status"] == "verified"
    assert admin.post(f"/api/admin/activities/{c['id']}/decide", json={"decision": "rejected"}).status_code == 409


def test_admin_site_content(client, admin):
    n = admin.post("/api/admin/site/news", json={"title": "Convocation on 30 January", "summary": "The 64th convocation will be held in the main auditorium.",
                                                 "category": "campus", "published_on": "2026-12-12"}).json()
    assert any(x["id"] == n["id"] for x in client.get("/api/public/news").json()["news"])
    assert admin.post("/api/admin/site/calendar", json={"academic_year": "2026-27", "semester": "Semester II", "kind": "holiday",
                                                        "title": "Maha Shivaratri", "start": "2027-03-06", "end": "2027-03-05"}).status_code == 400
    assert admin.delete(f"/api/admin/site/news/{n['id']}").json()["ok"]


def test_custom_learning_plan_and_resume_interview(student):
    p = student.post("/api/student/learning/custom", json={"goal_type": "track", "track": "DSA", "days": 10, "hours_per_week": 6,
                                                           "focus": ["practice", "quiz"], "level": "beginner"}).json()
    assert p["items"] and p["quiz"] and p["settings"]["days"] == 10
    assert student.get(f"/api/student/learning/{p['path_id']}").json()["title"]
    t = student.post("/api/student/study/threads", json={"scope": "path", "ref": str(p["path_id"])})
    assert t.status_code == 200
    text = ("Riya Verma\nriya@example.com\n\nPROJECTS\n- Built a heat exchanger sizing tool in Python that cut design time by 40%\n"
            "- Analysed 1,200 reactor readings to find the main causes of downtime\n\nSKILLS\n- Python, Excel, Aspen Plus\n") * 2
    r = student.post("/api/student/resume", files={"file": ("resume.txt", text.encode(), "text/plain")}, data={"target_role": ""}).json()
    rid = r.get("resume_id") or r.get("id")
    iv = student.post("/api/student/interview/start", json={"role_id": None, "resume_id": rid}).json()
    assert iv["total"] == 5
    assert student.get("/api/student/voice").json()["server"] is False  # no speech key in tests
