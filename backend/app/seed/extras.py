"""Seed the public site content, course catalogue details, study materials, question papers and campus activities.

Uses its own random generator so the core academic data stays identical to earlier seeds.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    Assessment, AssessmentQuestion, CalendarEvent, CampusActivity, Course, CourseMaterial, NewsItem, Offering, Setting,
    Student, TeachingAssignment, Term,
)
from ..services import campus_score as CS
from ..services.retrieval import index_material
from . import content as K
from .materials import MATERIALS, QUESTIONS


def _join(items: list[str]) -> str:
    items = [i.lower() if i[:1].isupper() and not i[:2].isupper() else i for i in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def course_details(db: Session) -> None:
    courses = list(db.scalars(select(Course)))
    by_dept_level: dict[tuple[int, int], list[Course]] = {}
    for c in courses:
        by_dept_level.setdefault((c.department_id, c.semester_level), []).append(c)
    for c in courses:
        c.description = K.DESCRIPTIONS.get(c.code) or (
            f"Covers {_join(c.topics_json)}, building skills in {_join(c.skills_json)}. "
            + ("Weekly experiments with lab reports and a viva." if c.is_lab else "Lectures, tutorials and a term project or assignment."))
        c.ltp = "0-0-4" if c.is_lab else ("3-0-2" if any(k in " ".join(c.skills_json) for k in ("Python", "programming", "Programming")) else "3-1-0")
        c.category = "Departmental elective" if c.semester_level >= 7 and not c.is_lab else "Programme core"
        if c.code in K.PREREQS:
            c.prerequisites_json = K.PREREQS[c.code]
            continue
        pre: list[str] = []
        for lvl in range(c.semester_level - 1, 0, -1):
            for p in by_dept_level.get((c.department_id, lvl), []):
                if set(map(str.lower, p.skills_json)) & set(map(str.lower, c.skills_json)) and len(pre) < 2:
                    pre.append(p.code)
        c.prerequisites_json = pre


def site_content(db: Session) -> None:
    db.add(Setting(key="institute", value_json=K.PROFILE))
    for title, cat, day, pinned, summary, body in K.NEWS:
        db.add(NewsItem(title=title, category=cat, published_on=day, pinned=pinned, summary=summary, body=body))
    for ay, sem, kind, title, start, end in K.CALENDAR:
        db.add(CalendarEvent(academic_year=ay, semester=sem, kind=kind, title=title, start=start, end=end))


def materials(db: Session, current_term: Term) -> int:
    code_to_course = {c.code: c for c in db.scalars(select(Course))}
    teacher = {}
    for o, ta in db.execute(select(Offering, TeachingAssignment).join(TeachingAssignment, TeachingAssignment.offering_id == Offering.id)
                            .where(Offering.term_id == current_term.id)).all():
        teacher[o.course_id] = (o.id, ta.faculty_id)
    n = 0
    written = {code for code, *_ in MATERIALS}
    for code, kind, week, title, desc, text in MATERIALS:
        c = code_to_course[code]
        off, fac = teacher.get(c.id, (None, None))
        m = CourseMaterial(course_id=c.id, offering_id=off, kind=kind, week=week, title=title, description=desc,
                           filename=title.split(" – ")[0].lower().replace(" ", "-") + ".md", text=text, uploaded_by=fac)
        db.add(m)
        db.flush()
        index_material(db, m)
        n += 1
    for c in code_to_course.values():
        off, fac = teacher.get(c.id, (None, None))
        weeks = "\n".join(f"- Weeks {2 * i + 1}–{2 * i + 2}: {t}" for i, t in enumerate(c.topics_json))
        text = (f"# {c.code} {c.title} – course outline\n\n## About the course\n{c.description}\n\n"
                f"## Topics and schedule\n{weeks}\n\n## Assessment\n"
                + ("Lab records 30%, viva 10%, lab test 30%, end-semester practical 30%." if c.is_lab else
                   "Two quizzes 20%, assignment 10%, mid-semester 30%, end-semester 40%. Relative grading with a fail floor of 35%.")
                + f"\n\n## Skills you build\n{_join(c.skills_json)}.")
        m = CourseMaterial(course_id=c.id, offering_id=off, kind="reference", week=None, title="Course outline and assessment plan",
                           description="Topics, week plan and how marks are split.", filename=f"{c.code.lower()}-outline.md", text=text,
                           uploaded_by=fac)
        db.add(m)
        db.flush()
        index_material(db, m)
        n += 1
    return n


def _template_questions(course: Course, a: Assessment) -> list[tuple[str, float, str, str, str]]:
    topics = course.topics_json or [course.title]
    count = 4 if a.type == "midsem" else 3 if a.type == "lab" else 2
    base = a.max_marks / count
    out = []
    for i in range(count):
        t = topics[i % len(topics)]
        if a.type == "lab":
            text = f"Record and analyse the experiment on {t.lower()}: aim, procedure, observations, calculations and conclusion."
            ans = f"A complete record of the {t.lower()} experiment with a labelled set-up sketch, a data table with units, one sample calculation and an error discussion."
            mis = "Missing the sample calculation or reporting results without units and error estimates."
        else:
            text = f"Explain {t.lower()} with a labelled sketch and solve the short numerical problem given in the paper."
            ans = f"State the governing idea of {t.lower()}, write the key equation with units, draw the sketch, then solve step by step and check the order of magnitude."
            mis = "Writing a definition only, skipping units, or not checking whether the numerical answer is physically sensible."
        out.append((text, round(base, 1), t, ans, mis))
    return out


def question_papers(db: Session, current_term: Term) -> int:
    n = 0
    rows = db.execute(select(Assessment, Offering, Course).join(Offering, Offering.id == Assessment.offering_id)
                      .join(Course, Course.id == Offering.course_id)
                      .where(Offering.term_id == current_term.id, Assessment.held_on.is_not(None))).all()
    for a, o, c in rows:
        qs = QUESTIONS.get(c.code, {}).get(a.name) or _template_questions(c, a)
        for i, (text, mx, topic, ans, mis) in enumerate(qs, start=1):
            db.add(AssessmentQuestion(assessment_id=a.id, qno=i, text=text, max_marks=mx, topic=topic, model_answer=ans, common_mistake=mis))
            n += 1
    return n


SPORTS = ["Athletics 400 m", "Basketball", "Football", "Cricket", "Table tennis", "Badminton", "Chess", "Volleyball", "Swimming 100 m"]
CULTURAL = ["Battle of bands", "Street play", "Classical dance", "Debate", "Quiz", "Photography", "Short film", "Poetry slam"]
TECH = [("hackathon", "Campus mobility hackathon"), ("hackathon", "Smart grid design contest"), ("club_project", "Robotics club rover"),
        ("open_source", "Merged pull request to an open-source library"), ("research_intern", "Summer research internship"),
        ("paper_conf", "Conference paper on process monitoring")]
LEAD = [("class_rep", "Class representative"), ("fest_core", "Cultural fest core team"), ("secretary", "Secretary, Chemical Engineering Society"),
        ("nss_ncc", "NSS – 100 service hours"), ("mentor", "First-year student mentor"), ("captain", "Hostel football captain")]


def activities(db: Session, today: date, demo_student_id: int, seed: int = 7) -> int:
    rng = random.Random(seed)
    year0 = date(2026, 7, 20)
    n = 0
    for s in db.scalars(select(Student)):
        if s.id == demo_student_id:
            plan = [("cultural", "Debate", "institute", "silver", "Debate"), ("technical", "Campus mobility hackathon", "institute", "participation", "hackathon"),
                    ("leadership", "Class representative", "institute", "participation", "class_rep"),
                    ("sports", "Badminton", "institute", "participation", "Badminton")]
            for cat, title, level, result, kind in plan:
                pts = CS.points_for(cat, kind, level, result)
                db.add(CampusActivity(student_id=s.id, category=cat, title=title, level=level, result=result, points=pts,
                                      occurred_on=year0 + timedelta(days=rng.randint(10, 130)), status="verified"))
                n += 1
            db.add(CampusActivity(student_id=s.id, category="cultural", title="Classical dance", level="inter_institute", result="participation",
                                  points=CS.points_for("cultural", "", "inter_institute", "participation"), occurred_on=date(2026, 12, 5),
                                  status="pending", evidence="Certificate uploaded to the Student Affairs portal"))
            n += 1
            continue
        flair = {k: rng.random() for k in ("sports", "cultural", "technical", "leadership")}
        for cat in flair:
            for _ in range(rng.choices([0, 1, 2, 3, 4], weights=[3, 3, 2, 1, 1] if flair[cat] > 0.5 else [6, 3, 1, 0.3, 0.1])[0]):
                level = rng.choices(["institute", "inter_institute", "national", "international"], weights=[60, 28, 10, 2])[0]
                result = rng.choices(["participation", "bronze", "silver", "gold"], weights=[60, 15, 13, 12])[0]
                if cat == "sports":
                    kind = title = rng.choice(SPORTS)
                elif cat == "cultural":
                    kind = title = rng.choice(CULTURAL)
                elif cat == "technical":
                    kind, title = rng.choice(TECH)
                else:
                    kind, title = rng.choice(LEAD)
                    level, result = "institute", "participation"
                if kind != "hackathon" and cat in ("technical", "leadership"):
                    level, result = "institute", "participation"
                pts = CS.points_for(cat, kind, level, result)
                status = "pending" if rng.random() < 0.06 else "verified"
                db.add(CampusActivity(student_id=s.id, category=cat, title=title, level=level, result=result, points=pts,
                                      occurred_on=year0 + timedelta(days=rng.randint(0, 140)), status=status,
                                      evidence="Result sheet from the organising committee" if status == "pending" else ""))
                n += 1
    return n


def build_extras(db: Session, today: date, demo_student_id: int) -> dict:
    term = db.scalar(select(Term).where(Term.is_current.is_(True)))
    course_details(db)
    site_content(db)
    db.flush()
    mats = materials(db, term)
    qs = question_papers(db, term)
    acts = activities(db, today, demo_student_id)
    return {"materials": mats, "questions": qs, "activities": acts}
