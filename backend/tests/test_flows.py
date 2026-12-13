"""End-to-end flows on the seeded demo data (all AI features run on their offline fallbacks here)."""
from __future__ import annotations

import uuid


def test_student_pages(student):
    for path in ("/api/student/home", "/api/student/academics", "/api/student/profile", "/api/student/careers",
                 "/api/student/opportunities", "/api/student/applications", "/api/student/fees", "/api/student/feedback",
                 "/api/student/progress", "/api/student/learning", "/api/student/interviews", "/api/student/resumes"):
        r = student.get(path)
        assert r.status_code == 200, (path, r.text[:300])
    home = student.get("/api/student/home").json()
    assert any(c["band"] in ("watch", "at_risk") for c in home["courses"])


def test_fee_payment_idempotent_and_receipt(student):
    inv = next(i for i in student.get("/api/student/fees").json()["invoices"] if i["balance"] > 0)
    key = uuid.uuid4().hex
    fail = student.post("/api/student/fees/pay", json={"invoice_id": inv["invoice_id"], "channel": "sim_upi", "outcome": "failure",
                                                       "idempotency_key": uuid.uuid4().hex}).json()
    assert fail["payment"]["status"] == "failed" and fail["invoice"]["balance"] == inv["balance"]
    r1 = student.post("/api/student/fees/pay", json={"invoice_id": inv["invoice_id"], "channel": "sim_upi", "idempotency_key": key}).json()
    r2 = student.post("/api/student/fees/pay", json={"invoice_id": inv["invoice_id"], "channel": "sim_upi", "idempotency_key": key}).json()
    assert r1["payment"]["payment_id"] == r2["payment"]["payment_id"]
    assert r1["invoice"]["status"] == "paid" and r1["invoice"]["balance"] == 0
    pdf = student.get(f"/api/student/fees/payments/{r1['payment']['payment_id']}/receipt.pdf")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"


def test_admin_offline_payment_verify(admin):
    inv = next(i for i in admin.get("/api/admin/fees/invoices?status=pending").json()["invoices"])
    p = admin.post("/api/admin/fees/payments", json={"invoice_id": inv["invoice_id"], "amount": inv["balance"], "channel": "offline_dd"}).json()
    assert p["status"] == "pending_verification"
    v = admin.post(f"/api/admin/fees/payments/{p['payment_id']}/verify").json()
    assert v["invoice"]["status"] == "paid"
    assert admin.post(f"/api/admin/fees/payments/{p['payment_id']}/verify").status_code == 400


def test_waiver_decision_requires_remarks(admin):
    w = admin.get("/api/admin/fees/waivers?status=submitted").json()["waivers"][0]
    assert admin.post(f"/api/admin/fees/waivers/{w['waiver_id']}/decide", json={"decision": "approved", "remarks": ""}).status_code == 400
    assert admin.post(f"/api/admin/fees/waivers/{w['waiver_id']}/decide",
                      json={"decision": "approved", "remarks": "Merit scholarship verified"}).status_code == 200


def test_apply_and_status_flow(student, faculty):
    opps = student.get("/api/student/opportunities?view=campus").json()["opportunities"]
    target = next((o for o in opps if o["match"]["eligible"] and not o["application_status"]), None)
    if target is None:
        return
    a = student.post(f"/api/student/opportunities/{target['id']}/apply", json={"cover_note": "Keen to learn."})
    assert a.status_code == 200
    assert student.post(f"/api/student/opportunities/{target['id']}/apply", json={}).status_code == 409


def test_marks_paste_and_publish(faculty):
    c = faculty.get("/api/faculty/courses").json()["courses"]
    oid = next(x["offering_id"] for x in c if x["code"] == "CHL501")
    marks = faculty.get(f"/api/faculty/courses/{oid}/marks").json()
    end = next(a for a in marks["assessments"] if a["held_on"] is None)
    text = "\n".join(f"{r['roll_no']}\t{round(end['max_marks'] * (0.35 + 0.06 * i), 1)}" for i, r in enumerate(marks["rows"]))
    prev = faculty.post(f"/api/faculty/courses/{oid}/assessments/{end['assessment_id']}/parse", json={"text": text}).json()
    assert not prev["problems"] and len(prev["rows"]) == len(marks["rows"])
    saved = faculty.put(f"/api/faculty/courses/{oid}/assessments/{end['assessment_id']}/scores", json={"scores": prev["rows"]}).json()
    assert saved["saved"] == len(marks["rows"])
    pub = faculty.post(f"/api/faculty/courses/{oid}/grading/publish", json={}).json()
    assert pub["published"] and sum(pub["distribution"].values()) == len(marks["rows"])
    assert faculty.get(f"/api/faculty/courses/{oid}/grades.pdf").content[:4] == b"%PDF"


def test_ai_features_degrade_gracefully(student):
    r = student.post("/api/student/careers/narrative").json()
    assert r["narrative"] and r["ai"]["degraded"] is True
    roles = student.get("/api/student/careers").json()["roles"]
    lp = student.post("/api/student/learning/long", json={"role_id": roles[0]["role_id"]}).json()
    assert lp["items"]
    offs = student.get("/api/student/academics").json()["current"]
    sp = student.post("/api/student/learning/short", json={"offering_id": offs[0]["offering_id"]}).json()
    assert sp["quiz"]
    q = student.post(f"/api/student/learning/{sp['path_id']}/quiz", json={"answers": [x["answer_index"] for x in sp["quiz"]]}).json()
    assert q["score_pct"] == 100
    iv = student.post("/api/student/interview/start", json={"role_id": "software_engineer"}).json()
    for _ in range(iv["total"]):
        student.post(f"/api/student/interview/{iv['interview_id']}/answer",
                     json={"answer": "In my project I built a Python tool that cut processing time by 40% using caching."})
    fin = student.post(f"/api/student/interview/{iv['interview_id']}/finish").json()
    assert 0 <= fin["overall"] <= 100
    cp = student.post("/api/copilot/chat", json={"message": "How am I doing in my courses?"}).json()
    assert cp["reply"]


def test_resume_upload_txt(student):
    text = ("Riya Verma\nriya@example.com | linkedin.com/in/riya\nEDUCATION\nB.Tech Chemical Engineering, CGPA 8.0\n"
            "PROJECTS\n- Built a Python model of a shell-and-tube heat exchanger that reduced design time by 30%\n"
            "- Worked on a HAZOP study for the lab distillation column\nSKILLS\nPython, Excel, Aspen Plus, Heat transfer\n"
            "EXPERIENCE\n- Summer intern, process safety, analysed 12 relief valves\n") * 2
    r = student.post("/api/student/resume", files={"file": ("resume.txt", text.encode(), "text/plain")},
                     data={"target_role": "process_safety_engineer"})
    assert r.status_code == 200, r.text
    assert 0 < r.json()["ats_score"] <= 100


def test_admin_pages(admin):
    for path in ("/api/admin/overview", "/api/admin/students", "/api/admin/faculty", "/api/admin/offerings", "/api/admin/fees/invoices",
                 "/api/admin/fees/payments", "/api/admin/fees/waivers", "/api/admin/opportunities", "/api/admin/placement/funnel",
                 "/api/admin/mlops", "/api/admin/llm/status", "/api/admin/audit", "/api/admin/admissions/peers",
                 "/api/admin/admissions/analytics"):
        r = admin.get(path)
        assert r.status_code == 200, (path, r.text[:300])
    st = admin.post("/api/admin/llm/chaos", json={"provider": "gemini", "disabled": True}).json()
    assert next(x for x in st["chain"] if x["provider"] == "gemini")["chaos_disabled"]
    admin.post("/api/admin/llm/chaos", json={"provider": "gemini", "disabled": False})
    assert admin.post("/api/admin/mlops/drift").status_code == 200


def test_public_admissions(client):
    r = client.get("/api/public/admissions/jee?rank=15000&category=OPEN&explain=true").json()
    assert r["options"] and r["explanation"]["summary"]
    n = client.get("/api/public/admissions/neet?rank=20000").json()
    assert "options" in n


def test_assessment_editor(faculty):
    c = faculty.get("/api/faculty/courses").json()["courses"]
    oid = next(x["offering_id"] for x in c if x["code"] == "CHL502")
    r = faculty.post(f"/api/faculty/courses/{oid}/assessments", json={"name": "Surprise quiz", "type": "quiz", "max_marks": 10, "weight_pct": 5}).json()
    assert r["weight_total"] == 105 and not r["weights_ok"]
    assert faculty.patch(f"/api/faculty/courses/{oid}/assessments/{r['assessment_id']}",
                         json={"name": "Surprise quiz", "type": "quiz", "max_marks": 20, "weight_pct": 5}).status_code == 200
    d = faculty.delete(f"/api/faculty/courses/{oid}/assessments/{r['assessment_id']}").json()
    assert d["weights_ok"]
    first = faculty.get(f"/api/faculty/courses/{oid}/marks").json()["assessments"][0]
    assert faculty.delete(f"/api/faculty/courses/{oid}/assessments/{first['assessment_id']}").status_code == 409


def test_grade_exports_and_seeded_resumes(faculty):
    oid = next(c["offering_id"] for c in faculty.get("/api/faculty/courses").json()["courses"] if c["code"] == "CHL501")
    csv_r = faculty.get(f"/api/faculty/courses/{oid}/grades.csv")
    assert csv_r.status_code == 200 and csv_r.headers["content-type"].startswith("text/csv")
    assert "attachment" in csv_r.headers["content-disposition"] and csv_r.text.startswith("roll_no,name")
    pdf_r = faculty.get(f"/api/faculty/courses/{oid}/grades.pdf")
    assert pdf_r.status_code == 200 and pdf_r.content[:4] == b"%PDF"
    # Seeded applicants to the professor's own postings carry resumes, so the ATS view can be opened.
    with_resume = 0
    for p in faculty.get("/api/faculty/postings").json()["postings"]:
        apps = faculty.get(f"/api/faculty/postings/{p['id']}/applicants").json()["applicants"]
        with_resume += sum(1 for a in apps if a["resume"] and 0 < a["resume"]["ats_score"] <= 100)
    assert with_resume >= 3
