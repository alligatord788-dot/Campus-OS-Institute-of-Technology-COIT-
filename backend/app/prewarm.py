"""Warm the LLM cache for the demo path so live answers are instant on stage.

Run from backend/ with the API stopped or running:  python -m app.prewarm
Prints provider names and timing only.
"""
from __future__ import annotations

import time

from sqlalchemy import select

from .authz.scope import Principal, resolve_scope
from .db import SessionLocal
from .models import Faculty, Offering, Student, User
from .services import career as CA
from .services import feedback as FB
from .services.students import skill_vector, student_context


def main() -> None:
    t0 = time.perf_counter()
    with SessionLocal() as db:
        ananya = db.scalar(select(User).where(User.role == "faculty", User.is_demo.is_(True)))
        fid = db.scalar(select(Faculty.id).where(Faculty.user_id == ananya.id))
        scope = resolve_scope(db, Principal(user_id=ananya.id, role="faculty", pid=fid))
        for oid in sorted(scope.offering_ids):
            o = db.get(Offering, oid)
            v = FB.view(db, o)
            print(f"feedback {o.course.code}: released={v['released']} model={v.get('summary_meta', {}).get('model')}")
        riya = db.scalar(select(Student).join(User).where(User.role == "student", User.is_demo.is_(True)))
        top = CA.recommend(skill_vector(db, riya), riya.career_goal, riya.interests_json, limit=4)
        _, meta = CA.narrative(student_context(db, riya), top)
        print(f"career narrative: {meta['provider']} ({meta['latency_ms']} ms)")
    print(f"done in {time.perf_counter() - t0:.1f}s")


if __name__ == "__main__":
    main()
