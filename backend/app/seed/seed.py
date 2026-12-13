"""Deterministic synthetic institute (BLUEPRINT §12).

Generative process (documented for the docs' Dataset section):
  ability a ~ N(0,1) per student, clipped to [-1.6, 2.2]; preparation p in 1..5 drawn from a;
  attendance% = clip(76 + 9a + 3(p-3) + N(0,6), 40, 100);
  assessment% = 100 * sigmoid(0.85 + 0.5a - 0.6d + 0.15(p-3) + 0.015(att-80) + N(0,0.35)), d ~ N(0,0.35) per course.
Run:  python -m app.seed.seed  (drops and recreates the database)
"""
from __future__ import annotations

import math
import random
import string
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from ..config import settings
from ..db import Base, SessionLocal, engine
from ..models import (
    ActivityLog, Admin, Applicant, Application, ApplicationEvent, Assessment, AssessmentScore, AttendanceRecord,
    AttendanceSession, Batch, Course, CourseFeedback, Department, Enrollment, Faculty, FeedbackSubmission, FeeInvoice,
    FeePayment, FeeWaiver, FinalGrade, Offering, Opportunity, Program, Rating, Resume, Student, TeachingAssignment, Term, User,
)
from ..security import hash_password
from ..services.grading import DEFAULT_BANDS, assign_grades
from ..services.resume import analyse as analyse_resume
from ..services.sentiment import score_text
from . import catalog as C

TODAY = date(2026, 12, 12)
BATCHES = [2023, 2024, 2025, 2026]
CURRENT_TERM = "2026-ODD"
DEMO_STUDENT_ROLL = "24CHE007"


def sig(x: float) -> float:
    return 1 / (1 + math.exp(-x))


def term_code(batch: int, sem: int) -> str:
    year = batch + sem // 2
    return f"{year}-{'ODD' if sem % 2 else 'EVEN'}"


def term_dates(code: str) -> tuple[date, date]:
    y, half = code.split("-")
    y = int(y)
    return (date(y, 7, 15), date(y, 11, 30)) if half == "ODD" else (date(y, 1, 5), date(y, 5, 10))


def email_for(name: str, domain: str = "campusos.demo") -> str:
    return name.lower().replace(" ", ".").replace("'", "") + "@" + domain


def _ref(rng: random.Random, channel: str, day: date) -> str:
    tag = {"sim_upi": "UPI", "sim_card": "CARD", "sim_challan": "CHLN", "offline_cash": "CASH", "offline_dd": "DD", "offline_neft": "NEFT"}[channel]
    return f"{'SIM' if channel.startswith('sim') else 'OFF'}-{tag}-{day:%Y%m%d}-" + "".join(rng.choices(string.ascii_uppercase + string.digits, k=6))


def build(db: Session, seed: int = 42) -> dict:
    rng = random.Random(seed)
    pw = hash_password(settings.demo_password)

    # ---------------- organisation
    depts = {code: Department(code=code, name=name) for code, name, _ in C.DEPARTMENTS}
    prefix = {code: p for code, _, p in C.DEPARTMENTS}
    batches = {y: Batch(admission_year=y, label=f"Batch {y}") for y in BATCHES}
    prog = Program(code="BTECH", name="B.Tech.", duration_semesters=8)
    db.add_all([*depts.values(), *batches.values(), prog])
    db.flush()

    term_codes = sorted({term_code(b, s) for b in BATCHES for s in range(1, 8) if term_code(b, s) <= CURRENT_TERM})
    terms = {}
    for code in term_codes:
        s, e = term_dates(code)
        terms[code] = Term(code=code, start_date=s, end_date=e, is_current=(code == CURRENT_TERM))
    db.add_all(terms.values())

    courses: dict[tuple[str, int], list[Course]] = {}
    for dcode, levels in C.COURSES.items():
        for lvl, items in enumerate(levels, start=1):
            row = []
            for j, (title, skills, topics, is_lab) in enumerate(items, start=1):
                code = f"{prefix[dcode]}{'P' if is_lab else 'L'}{lvl}{j:02d}"  # e.g. CHL501 = sem 5, course 1
                row.append(Course(code=code, title=title, department=depts[dcode], credits=2 if is_lab else 4,
                                  semester_level=lvl, is_lab=is_lab, skills_json=skills, topics_json=topics))
            courses[(dcode, lvl)] = row
            db.add_all(row)
    # Demo professor teaches CHL501 Heat Transfer, CHL502 Chemical Reaction Engineering, CHP701 Process Control Lab
    db.flush()

    # ---------------- people
    def mk_user(name: str, role: str, demo: bool = False, email: str | None = None) -> User:
        u = User(email=email or email_for(name), name=name, password_hash=pw, role=role, is_demo=demo)
        db.add(u)
        return u

    admins = []
    for i, (name, title) in enumerate(C.ADMINS):
        u = mk_user(name, "admin", demo=(i == 0))
        a = Admin(user=u, title=title)
        admins.append(a)
        db.add(a)
    faculty: dict[str, list[Faculty]] = {}
    for dcode, people in C.FACULTY.items():
        faculty[dcode] = []
        for name, desig, lab in people:
            u = mk_user(name, "faculty", demo=(name == "Ananya Rao"))
            f = Faculty(user=u, department=depts[dcode], designation=desig, lab=lab)
            faculty[dcode].append(f)
            db.add(f)

    used_names: set[str] = set()
    students: list[Student] = []
    ability: dict[int, float] = {}
    for dcode in depts:
        for by in BATCHES:
            for k in range(1, 11):
                roll = f"{str(by)[2:]}{dcode}{k:03d}"
                if roll == DEMO_STUDENT_ROLL:
                    name, a = "Riya Verma", 0.75
                else:
                    while True:
                        name = f"{rng.choice(C.FIRST)} {rng.choice(C.LAST)}"
                        if name not in used_names and name != "Riya Verma":
                            break
                    a = max(-1.6, min(2.2, rng.gauss(0, 1)))  # floor keeps CGPAs in a plausible range
                used_names.add(name)
                prep = max(1, min(5, round(3 + 0.9 * a + rng.gauss(0, 0.7))))
                cur_sem = {2023: 7, 2024: 5, 2025: 3, 2026: 1}[by]
                u = mk_user(name, "student", demo=(roll == DEMO_STUDENT_ROLL), email=f"{roll.lower()}@campusos.demo")
                interests = rng.sample(C.INTERESTS[dcode], 2)
                skills = rng.sample(C.EXTRA_SKILLS[dcode], 2)
                goal = rng.choice(C.GOALS[dcode])
                if roll == DEMO_STUDENT_ROLL:
                    interests, skills, goal, prep = ["Process design", "Research"], ["Excel", "Communication"], "Process Engineer", 3
                s = Student(user=u, roll_no=roll, department=depts[dcode], batch=batches[by], program_id=prog.id,
                            current_semester=cur_sem, interests_json=interests, skills_json=skills,
                            career_goal=goal, prep_level=prep)
                students.append(s)
                db.add(s)
                ability[id(s)] = a
    db.flush()
    ab = {s.id: ability[id(s)] for s in students}
    demo_student = next(s for s in students if s.roll_no == DEMO_STUDENT_ROLL)

    # ---------------- history (completed semesters): final grades with summary features
    course_difficulty = {c.id: rng.gauss(0, 0.35) for row in courses.values() for c in row}
    offerings: dict[tuple[int, str], Offering] = {}

    def get_offering(course: Course, tcode: str) -> Offering:
        key = (course.id, tcode)
        if key not in offerings:
            o = Offering(course=course, term=terms[tcode], section="A")
            db.add(o)
            offerings[key] = o
        return offerings[key]

    cgpa_state: dict[int, list[tuple[float, int]]] = {s.id: [] for s in students}
    by_group: dict[tuple[str, int], list[Student]] = {}
    for s in students:
        by_group.setdefault((s.department.code, s.batch.admission_year), []).append(s)

    for (dcode, by), group in sorted(by_group.items()):
        cur_sem = group[0].current_semester
        for sem in range(1, cur_sem):
            tcode = term_code(by, sem)
            for course in courses[(dcode, sem)]:
                off = get_offering(course, tcode)
                db.flush()
                d = course_difficulty[course.id]
                feats = {}
                for s in group:
                    a = ab[s.id]
                    att = max(40, min(100, 76 + 9 * a + 3 * (s.prep_level - 3) + rng.gauss(0, 6)))
                    base = 0.85 + 0.5 * a - 0.6 * d + 0.15 * (s.prep_level - 3) + 0.015 * (att - 80)
                    early = 100 * sig(base + rng.gauss(0, 0.35))
                    internal = 100 * sig(base + rng.gauss(0, 0.30))
                    endsem = 100 * sig(base + rng.gauss(0, 0.38))
                    total = round(0.25 * early + 0.30 * internal + 0.45 * endsem, 2)
                    prior = cgpa_state[s.id]
                    prior_cgpa = round(sum(g * c for g, c in prior) / sum(c for _, c in prior), 2) if prior else None
                    feats[s.id] = (att, early, internal, total, prior_cgpa)
                grades = assign_grades({sid: f[3] for sid, f in feats.items()}, DEFAULT_BANDS, 35.0)
                for s in group:
                    att, early, internal, total, prior_cgpa = feats[s.id]
                    g = grades[s.id]
                    db.add(FinalGrade(offering_id=off.id, student_id=s.id, total_pct=total, rank_in_class=g["rank"],
                                      grade_label=g["grade_label"], grade_point=g["grade_point"],
                                      attendance_pct=round(att, 1), early_pct=round(early, 1), internal_pct=round(internal, 1),
                                      prep_level=s.prep_level, prior_cgpa=prior_cgpa))
                    db.add(Enrollment(offering_id=off.id, student_id=s.id, status="completed"))
                for s in group:
                    cgpa_state[s.id].append((grades[s.id]["grade_point"], course.credits))
    db.flush()
    cgpa = {sid: (round(sum(g * c for g, c in v) / sum(c for _, c in v), 2) if v else None) for sid, v in cgpa_state.items()}

    # ---------------- current term: offerings, teaching, enrollments, assessments, attendance
    cur = terms[CURRENT_TERM]
    current_offerings: dict[str, list[Offering]] = {d: [] for d in depts}
    for dcode in depts:
        for lvl in (1, 3, 5, 7):
            for course in courses[(dcode, lvl)]:
                o = get_offering(course, CURRENT_TERM)
                current_offerings[dcode].append(o)
    db.flush()

    ananya = faculty["CHE"][0]
    ananya_codes = {"CHL501", "CHL502", "CHP701"}
    for dcode, offs in current_offerings.items():
        fac = faculty[dcode]
        if dcode == "CHE":
            others = [o for o in offs if o.course.code not in ananya_codes]
            for o in offs:
                if o.course.code in ananya_codes:
                    db.add(TeachingAssignment(offering_id=o.id, faculty_id=ananya.id))
            for i, o in enumerate(others):
                db.add(TeachingAssignment(offering_id=o.id, faculty_id=fac[1 + (0 if i < 5 else 1)].id))
        else:
            for i, o in enumerate(offs):
                db.add(TeachingAssignment(offering_id=o.id, faculty_id=fac[i % 3].id))

    sessions_dates = [cur.start_date + timedelta(days=d) for d in range(0, 135) if (cur.start_date + timedelta(days=d)).weekday() in (0, 3)]
    att_rate: dict[tuple[int, int], float] = {}
    for (dcode, by), group in by_group.items():
        lvl = group[0].current_semester
        for course in courses[(dcode, lvl)]:
            o = offerings[(course.id, CURRENT_TERM)]
            for s in group:
                db.add(Enrollment(offering_id=o.id, student_id=s.id, status="enrolled"))
            d = course_difficulty[course.id]
            if course.is_lab:
                specs = [("Lab records", "lab", 30, 30, date(2026, 10, 20)), ("Viva", "quiz", 10, 10, date(2026, 9, 18)),
                         ("Lab test", "midsem", 30, 30, date(2026, 9, 25)), ("End-sem practical", "endsem", 30, 30, None)]
            else:
                specs = [("Quiz 1", "quiz", 10, 10, date(2026, 8, 21)), ("Quiz 2", "quiz", 10, 10, date(2026, 10, 9)),
                         ("Assignment", "assignment", 20, 10, date(2026, 10, 30)), ("Mid-sem", "midsem", 30, 30, date(2026, 9, 24)),
                         ("End-sem", "endsem", 50, 40, None)]
            asmts = []
            for name, typ, mx, w, held in specs:
                asmt = Assessment(offering_id=o.id, name=name, type=typ, max_marks=mx, weight_pct=w, held_on=held)
                db.add(asmt)
                asmts.append(asmt)
            db.flush()
            for s in group:
                a = ab[s.id]
                att = max(40, min(100, 76 + 9 * a + 3 * (s.prep_level - 3) + rng.gauss(0, 6)))
                if s.id == demo_student.id and course.code == "CHL502":
                    att = 64.0  # the demo student's weak course (drives the risk card)
                att_rate[(o.id, s.id)] = att
                for asmt in asmts:
                    if asmt.held_on is None:
                        continue  # end-sem not yet held: professor enters it in the demo
                    adj = -1.1 if (s.id == demo_student.id and course.code == "CHL502") else 0.0
                    pct = sig(0.85 + 0.5 * a - 0.6 * d + 0.15 * (s.prep_level - 3) + 0.015 * (att - 80) + adj + rng.gauss(0, 0.38))
                    absent = rng.random() < 0.02
                    db.add(AssessmentScore(assessment_id=asmt.id, student_id=s.id,
                                           score=None if absent else round(pct * asmt.max_marks * 2) / 2))
            for i, day in enumerate(d_ for d_ in sessions_dates if d_ <= TODAY):
                sess = AttendanceSession(offering_id=o.id, session_date=day, slot=1, method="manual")
                db.add(sess)
                db.flush()
                for s in group:
                    present = rng.random() * 100 < att_rate[(o.id, s.id)]
                    db.add(AttendanceRecord(session_id=sess.id, student_id=s.id, status="present" if present else "absent"))
    db.flush()

    # ---------------- feedback (anonymous)
    fb_plan = {"CHL501": 9, "CHL502": 8, "CHP701": 3}
    for dcode, offs in current_offerings.items():
        for o in offs:
            n = fb_plan.get(o.course.code, rng.choice([0, 2, 4, 6, 7]))
            enrolled = [s for s in by_group[(dcode, {1: 2026, 3: 2025, 5: 2024, 7: 2023}[o.course.semester_level])]]
            pool = [s for s in enrolled if not (s.id == demo_student.id and o.course.code == "CHL502")]
            for s in rng.sample(pool, min(n, len(pool))):
                kind = rng.choices(["positive", "negative", "mixed"], weights=[4, 3, 3])[0]
                comment = rng.choice(C.FEEDBACK_COMMENTS[kind])
                ratings = {k: max(1, min(5, round({"positive": 4.3, "negative": 2.4, "mixed": 3.3}[kind] + rng.gauss(0, 0.6))))
                           for k in ("clarity", "pace", "difficulty", "support")}
                label, score = score_text(comment)
                db.add(FeedbackSubmission(offering_id=o.id, student_id=s.id, submitted_on=date(2026, 11, rng.randint(10, 28))))
                db.add(CourseFeedback(offering_id=o.id, term_id=cur.id, ratings_json=ratings, comment=comment,
                                      sentiment_label=label, sentiment_score=score))

    # ---------------- fees
    prev_term = terms["2026-EVEN"]
    components = {"Tuition": 85000, "Hostel": 32000, "Examination": 2500, "Library and labs": 4500}
    total_fee = float(sum(components.values()))
    admin_user_id = admins[0].user_id
    for idx, s in enumerate(students):
        if s.batch.admission_year <= 2025:
            inv0 = FeeInvoice(student_id=s.id, term_id=prev_term.id, amount_due=total_fee, amount_paid=total_fee,
                              due_date=date(2026, 1, 20), status="paid", components_json=components)
            db.add(inv0)
            db.flush()
            db.add(FeePayment(invoice_id=inv0.id, amount=total_fee, channel="sim_upi", source="student_simulated", status="success",
                              reference=_ref(rng, "sim_upi", date(2026, 1, 15)), paid_on=datetime(2026, 1, 15, 11, 5)))
        r = rng.random()
        if s.id == demo_student.id:
            r = 0.95
        if r < 0.70:
            inv = FeeInvoice(student_id=s.id, term_id=cur.id, amount_due=total_fee, amount_paid=total_fee, due_date=date(2026, 8, 14),
                             status="paid", components_json=components)
            db.add(inv)
            db.flush()
            ch = rng.choice(["sim_upi", "sim_upi", "sim_card", "sim_challan", "offline_neft", "offline_dd"])
            day = date(2026, 8, rng.randint(1, 13))
            src = "student_simulated" if ch.startswith("sim") else "admin_recorded"
            db.add(FeePayment(invoice_id=inv.id, amount=total_fee, channel=ch, source=src,
                              status="success" if src == "student_simulated" else "verified",
                              reference=_ref(rng, ch, day), paid_on=datetime(day.year, day.month, day.day, 10, 30),
                              recorded_by=admin_user_id if src == "admin_recorded" else None,
                              verified_by=admin_user_id if src == "admin_recorded" else None,
                              verified_at=datetime(day.year, day.month, day.day, 16, 0) if src == "admin_recorded" else None))
        elif r < 0.90:
            inv = FeeInvoice(student_id=s.id, term_id=cur.id, amount_due=total_fee, amount_paid=0, due_date=date(2026, 12, 31),
                             status="pending", components_json=components)
            db.add(inv)
            db.flush()
            if idx % 7 == 0:  # offline payment awaiting verification
                db.add(FeePayment(invoice_id=inv.id, amount=total_fee, channel="offline_dd", source="admin_recorded",
                                  status="pending_verification", reference=_ref(rng, "offline_dd", date(2026, 12, 8)),
                                  paid_on=datetime(2026, 12, 8, 12, 0), recorded_by=admins[1].user_id))
        else:
            inv = FeeInvoice(student_id=s.id, term_id=cur.id, amount_due=total_fee, amount_paid=0, due_date=date(2026, 8, 14),
                             status="overdue", components_json=components)
            db.add(inv)
    db.flush()
    waiver_plan = ["submitted"] * 5 + ["approved"] * 4 + ["rejected"] * 3
    waiver_students = rng.sample([s for s in students if s.id != demo_student.id], 12)
    reasons = {"merit": "Top 5% in previous semester; requesting merit waiver.",
               "need_based": "Family income below the institute threshold; documents submitted to the office.",
               "sports": "Represented the institute at the inter-university athletics meet.",
               "sc_st_scholarship": "Eligible for the government post-matric scholarship; requesting tuition adjustment.",
               "other": "Medical leave for four weeks this term; requesting partial hostel fee waiver."}
    for st, status in zip(waiver_students, waiver_plan):
        typ = rng.choice(list(reasons))
        amt = rng.choice([20000, 30000, 42500, 85000])
        w = FeeWaiver(student_id=st.id, term_id=cur.id, type=typ, requested_amount=amt, reason=reasons[typ], status=status)
        if status != "submitted":
            w.reviewer_id = admin_user_id
            w.remarks = "Documents verified; approved as per policy." if status == "approved" else "Does not meet the published criteria for this term."
            w.decided_at = datetime(2026, 11, rng.randint(1, 28), 15, 0)
        db.add(w)

    # ---------------- opportunities
    sana_menon = faculty["CHE"]
    campus = [
        (ananya, "campus_research", "Catalyst screening for green hydrogen", "Screen nickel-based catalysts for ammonia cracking using kinetic models and lab data; write up results for a group report.",
         ["Python", "Reaction kinetics", "Data analysis", "Technical writing"], ["CHE"], [2023, 2024], 7.0, "₹8,000/month", True),
        (ananya, "campus_lab", "CFD lab internship: packed-bed reactor flow", "Set up and validate CFD models of flow and heat transfer in a packed-bed reactor.",
         ["CFD", "Python", "Heat transfer", "Fluid mechanics"], ["CHE", "ME"], [2023, 2024, 2025], 6.5, "₹6,000/month", True),
        (ananya, "campus_ta", "Teaching assistant: Heat Transfer (CHL501)", "Run weekly tutorials, grade assignments and hold one office hour per week.",
         ["Heat transfer", "Communication", "MATLAB"], ["CHE"], [2023], 7.5, "₹5,000/month", False),
        (ananya, "campus_research", "Process safety case study (HAZOP)", "Prepare a HAZOP study for a pilot-scale reactor and present it to the lab.",
         ["Process safety", "HAZOP", "Technical writing"], ["CHE"], [2023, 2024], 6.0, "Credit only", True),
        (faculty["CSE"][1], "campus_research", "ML for student-success analytics", "Build and evaluate early-warning models on anonymised academic data.",
         ["Python", "Machine learning", "Statistics"], ["CSE", "EE", "CHE"], [2023, 2024], 7.5, "₹10,000/month", True),
        (faculty["EE"][1], "campus_lab", "Embedded systems lab internship", "Prototype low-power sensor nodes on ARM microcontrollers.",
         ["Embedded C", "Microcontrollers", "PCB design"], ["EE", "CSE"], [2024, 2025], 6.5, "₹6,000/month", False),
    ]
    opps: list[Opportunity] = []
    for fac, typ, title, desc, skills, deps, bats, mc, stip, credit in campus:
        o = Opportunity(type=typ, title=title, description=desc, organisation=fac.lab or C.INSTITUTE, posted_by_role="faculty",
                        posted_by_id=fac.id, department_id=fac.department_id, eligible_departments_json=deps, eligible_batches_json=bats,
                        min_cgpa=mc, skills_required_json=skills, stipend_or_ctc=stip, credit_option=credit,
                        location="On campus", mode="onsite", deadline=date(2027, 1, rng.randint(5, 25)), status="open", verified=True)
        opps.append(o)
        db.add(o)
    placement = admins[1]
    for org, title, typ, skills, deps, bats, mc, pay, loc, mode, verified in C.CORPORATE:
        o = Opportunity(type=typ, title=title, description=f"{title} at {org}. Fictional listing for demonstration.", organisation=org,
                        posted_by_role="admin", posted_by_id=placement.id, eligible_departments_json=deps, eligible_batches_json=bats,
                        min_cgpa=mc, skills_required_json=skills, stipend_or_ctc=pay, location=loc, mode=mode,
                        deadline=date(2027, 1, rng.randint(8, 30)), status="open", verified=verified)
        opps.append(o)
        db.add(o)
    db.flush()

    # ---------------- applications with event history
    def eligible(s: Student, o: Opportunity) -> bool:
        return ((not o.eligible_departments_json or s.department.code in o.eligible_departments_json)
                and (not o.eligible_batches_json or s.batch.admission_year in o.eligible_batches_json)
                and (cgpa[s.id] or 0) >= o.min_cgpa)

    flows = [["applied"], ["applied", "shortlisted"], ["applied", "shortlisted", "interview"],
             ["applied", "shortlisted", "interview", "accepted"], ["applied", "rejected"], ["applied", "shortlisted", "rejected"]]
    # Synthetic resumes for most applicants, so reviewers can open an ATS view. A separate RNG keeps
    # every other seeded value (admission pool, fees, ...) identical to earlier seeds.
    rrng = random.Random(4242)
    resume_of: dict[int, Resume | None] = {}

    def resume_for(s: Student, o: Opportunity) -> Resume | None:
        if s.id in resume_of:
            return resume_of[s.id]
        if rrng.random() > 0.7:
            resume_of[s.id] = None
            return None
        skills = list(dict.fromkeys(list(s.skills_json) + rrng.sample(o.skills_required_json, min(2, len(o.skills_required_json)))))
        strong = rrng.random() < 0.6
        exp = (["Built a Python script that cut weekly lab report preparation from 6 hours to 2 hours",
                f"Led a team of {rrng.randint(3, 6)} students in a design project, finishing {rrng.randint(1, 3)} weeks ahead of schedule"]
               if strong else ["Worked on data entry for a department survey", "Helped with organising the technical fest"])
        projects = [f"Analysed {rrng.randint(200, 2000)} plant readings to find the {rrng.choice(['top three', 'main'])} causes of downtime",
                    f"Designed a {rrng.choice(['heat exchanger', 'control loop', 'test rig', 'dashboard'])} model and validated it against {rrng.randint(3, 12)} measured cases"]
        if not strong:
            projects = projects[:1] + ["Responsible for documentation of the mini project"]
        text = "\n".join([
            s.user.name, f"{s.user.email} | Campus OS demo profile", "",
            "EDUCATION", f"- B.Tech, {s.department.name} (batch {s.batch.admission_year}), CGPA {cgpa[s.id] or 0:.2f}", "",
            "EXPERIENCE", *[f"- {b}" for b in exp], "",
            "PROJECTS", *[f"- {b}" for b in projects], "",
            "SKILLS", "- " + ", ".join(skills + list(s.interests_json)), "",
            "ACHIEVEMENTS", f"- Ranked in the top {rrng.choice([5, 10, 15, 20])}% of the class in {rrng.choice(['Heat Transfer', 'Thermodynamics', 'Data Structures', 'Fluid Mechanics', 'Circuits'])}",
            "", "Synthetic resume generated for the demo.",
        ])
        a = analyse_resume(text, None)
        r = Resume(student_id=s.id, filename=f"{s.roll_no}_resume.txt", text=text, parsed_json={}, skills_json=a["skills"],
                   ats_score=a["ats_score"], analysis_json=a)
        db.add(r)
        db.flush()
        resume_of[s.id] = r
        return r

    n_apps = 0
    for o in opps:
        cands = [s for s in students if eligible(s, o) and s.id != demo_student.id]
        for s in rng.sample(cands, min(len(cands), rng.randint(2, 5))):
            flow = rng.choice(flows)
            res = resume_for(s, o)
            app = Application(opportunity_id=o.id, student_id=s.id, match_score=0, status=flow[-1], cover_note="",
                              resume_id=res.id if res else None)
            db.add(app)
            db.flush()
            prev = None
            for k, st in enumerate(flow):
                db.add(ApplicationEvent(application_id=app.id, from_status=prev, to_status=st,
                                        actor_id=None if k == 0 else (admins[1].user_id if o.posted_by_role == "admin" else None),
                                        at=datetime(2026, 12, 1 + k * 2, 10, 0)))
                prev = st
            n_apps += 1
    safety = next(o for o in opps if o.title.startswith("Summer Intern — Process Safety"))
    app = Application(opportunity_id=safety.id, student_id=demo_student.id, status="shortlisted", match_score=0)
    db.add(app)
    db.flush()
    db.add(ApplicationEvent(application_id=app.id, from_status=None, to_status="applied", at=datetime(2026, 12, 2, 9, 0)))
    db.add(ApplicationEvent(application_id=app.id, from_status="applied", to_status="shortlisted", actor_id=admins[1].user_id,
                            note="Resume shortlisted for the online test.", at=datetime(2026, 12, 6, 17, 0)))
    n_apps += 1

    # ---------------- admission applicants (synthetic JEE pool)
    cats = ["OPEN"] * 40 + ["OBC-NCL"] * 27 + ["SC"] * 15 + ["EWS"] * 10 + ["ST"] * 8
    states = ["Maharashtra", "Uttar Pradesh", "Telangana", "Rajasthan", "Bihar", "Karnataka", "Tamil Nadu", "Delhi", "Gujarat", "West Bengal"]
    for i in range(300):
        rank = int(math.exp(rng.uniform(math.log(2500), math.log(120000))))
        db.add(Applicant(name=f"Applicant {i + 1:03d}", exam="JEE", rank=rank, category=rng.choice(cats),
                         gender_pool=rng.choice(["Gender-Neutral"] * 3 + ["Female-only (including Supernumerary)"]),
                         home_state=rng.choice(states), preferences_json=rng.sample(["CHE", "CSE", "EE", "ME"], 3)))

    # ---------------- gamification history (last 60 days)
    kinds = [("lesson", 10), ("quiz", 15), ("interview", 30), ("attendance", 5), ("resume", 15), ("application", 10)]
    for s in students:
        diligence = sig(ab[s.id] + 0.3 * (s.prep_level - 3))
        rating = 1200.0
        tasks = 0
        for day_off in range(60):
            if rng.random() < 0.25 + 0.6 * diligence:
                for _ in range(rng.randint(1, 3)):
                    kind, xp = rng.choice(kinds)
                    db.add(ActivityLog(user_id=s.user_id, kind=kind, xp=xp, occurred_on=TODAY - timedelta(days=day_off)))
                    perf = 1.0 if rng.random() < 0.35 + 0.5 * diligence else 0.0
                    diff = 1200 + 300 * rng.random()
                    exp_ = 1 / (1 + 10 ** ((diff - rating) / 400))
                    rating += (48 if tasks < 10 else 32) * (perf - exp_)
                    tasks += 1
        db.add(Rating(user_id=s.user_id, rating=round(rating, 1), tasks_done=tasks))

    db.flush()
    from .extras import build_extras
    extra = build_extras(db, TODAY, demo_student.id)
    db.commit()
    return {"students": len(students), "faculty": sum(len(v) for v in faculty.values()), "offerings": len(offerings),
            "opportunities": len(opps), "applications": n_apps, "demo_student_id": demo_student.id, "demo_faculty_id": ananya.id, **extra}


def reset_and_seed(seed: int = 42) -> dict:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        return build(db, seed)


if __name__ == "__main__":
    import json
    print(json.dumps(reset_and_seed(), indent=2))
