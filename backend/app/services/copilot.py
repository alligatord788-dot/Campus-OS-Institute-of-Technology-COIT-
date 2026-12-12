"""Shared Copilot (BLUEPRINT §10.7): one endpoint, context built from the caller's Scope only."""
from __future__ import annotations

import re

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..authz.scope import Scope
from ..llm.router import data_block, get_router
from ..llm.schemas import CopilotOut
from ..models import FeeInvoice, FeePayment, FeeWaiver, Offering, Opportunity, Student
from . import academics as A
from .students import student_context
from .fmt import inr

ACTIONS = {
    "student": {"open_page": ["/student", "/student/academics", "/student/careers", "/student/learning", "/student/interview",
                              "/student/opportunities", "/student/fees", "/student/feedback", "/student/resume", "/student/profile"]},
    "faculty": {"open_page": ["/faculty", "/faculty/courses", "/faculty/research"]},
    "admin": {"open_page": ["/admin", "/admin/fees", "/admin/admissions", "/admin/opportunities", "/admin/mlops",
                            "/admin/reliability", "/admin/directory", "/admin/audit"]},
}


def context_for(db: Session, scope: Scope, page: dict | None) -> dict:
    if scope.role == "student":
        s = db.get(Student, scope.principal.pid)
        return {"role": "student", **student_context(db, s, page)}
    if scope.role == "faculty":
        offs = [db.get(Offering, oid) for oid in sorted(scope.offering_ids)]
        courses = []
        term = A.current_term(db)
        from .students import forecast, class_means
        for o in offs:
            if o is None or o.term_id != term.id:
                continue
            means = class_means(db, o)
            ids = A.enrolled_ids(db, o.id)
            risk = 0
            for sid in ids:
                f = forecast(db, db.get(Student, sid), o, means)
                risk += bool(f and f["band"] == "at_risk")
            courses.append({"offering_id": o.id, "code": o.course.code, "title": o.course.title, "students": len(ids), "at_risk": risk})
        posts = db.scalars(select(Opportunity).where(Opportunity.id.in_(scope.posting_ids))).all() if scope.posting_ids else []
        return {"role": "faculty", "name": scope.principal.name, "courses": courses,
                "postings": [{"id": p.id, "title": p.title, "status": p.status} for p in posts], "page": page or {}}
    inv = db.execute(select(FeeInvoice.status, func.count(), func.sum(FeeInvoice.amount_due - FeeInvoice.amount_paid - FeeInvoice.amount_waived))
                     .group_by(FeeInvoice.status)).all()
    return {"role": "admin", "name": scope.principal.name,
            "fees": {st: {"count": n, "outstanding": round(o or 0)} for st, n, o in inv},
            "pending_verifications": db.scalar(select(func.count()).select_from(FeePayment).where(FeePayment.status == "pending_verification")),
            "pending_waivers": db.scalar(select(func.count()).select_from(FeeWaiver).where(FeeWaiver.status == "submitted")),
            "open_opportunities": db.scalar(select(func.count()).select_from(Opportunity).where(Opportunity.status == "open")),
            "page": page or {}}


def _fallback(role: str, ctx: dict, message: str) -> dict:
    m = message.lower()
    if role == "student":
        weak = [c for c in ctx.get("courses", []) if c.get("band") in ("at_risk", "watch") and not c.get("grade")]
        if any(w in m for w in ("risk", "grade", "marks", "attendance", "course", "exam", "doing")):
            if weak:
                c = weak[0]
                return {"reply": f"{c['code']} {c['title']} needs attention: attendance {c['attendance_pct']}%, marks so far {c['marks_pct']}%, "
                                 f"forecast {c['predicted_pct']}% ({c['band'].replace('_', ' ')}). Main drivers: {', '.join(c['top_factors']) or 'n/a'}. "
                                 "I can open a short revision plan for it.",
                        "action": {"type": "open_page", "args": {"path": "/student/learning"}}}
            return {"reply": "All your current courses are on track. Keep attendance above 75% before the end-sem.", "action": None}
        if any(w in m for w in ("job", "intern", "opportunit", "apply")):
            return {"reply": "Your best-matching opportunities are ranked by match % on the Opportunities page.",
                    "action": {"type": "open_page", "args": {"path": "/student/opportunities"}}}
        if any(w in m for w in ("fee", "pay", "due", "waiver")):
            return {"reply": "Your invoice, payment options and waiver requests are on the Fees page.",
                    "action": {"type": "open_page", "args": {"path": "/student/fees"}}}
        if any(w in m for w in ("career", "role", "resume", "skill")):
            return {"reply": f"Your goal is {ctx.get('career_goal') or 'not set yet'}. The Careers page shows role fit and skill gaps.",
                    "action": {"type": "open_page", "args": {"path": "/student/careers"}}}
        return {"reply": f"Hi {ctx.get('name', '').split(' ')[0]}! I can explain your course forecasts, suggest opportunities, "
                         "or open your fees, careers and learning pages. What would you like?", "action": None}
    if role == "faculty":
        risky = sorted(ctx.get("courses", []), key=lambda c: -c["at_risk"])
        if risky and any(w in m for w in ("risk", "student", "struggl", "class", "course")):
            c = risky[0]
            return {"reply": f"{c['code']} has {c['at_risk']} of {c['students']} students forecast at risk. Open the course to see who and why.",
                    "action": {"type": "open_page", "args": {"path": f"/faculty/courses/{c['offering_id']}"}}}
        return {"reply": "I can summarise at-risk students per course, course feedback, or applicants to your research postings.",
                "action": None}
    f = ctx.get("fees", {})
    over = f.get("overdue", {})
    if any(w in m for w in ("fee", "overdue", "pending", "verify", "waiver")):
        return {"reply": f"{over.get('count', 0)} invoices are overdue ({inr(over.get('outstanding', 0))} outstanding). "
                         f"{ctx.get('pending_verifications', 0)} offline payments await verification and "
                         f"{ctx.get('pending_waivers', 0)} waiver requests await a decision.",
                "action": {"type": "open_page", "args": {"path": "/admin/fees"}}}
    return {"reply": "I can report fee status, placement funnel, model health or LLM reliability. What do you need?", "action": None}


def chat(db: Session, scope: Scope, message: str, page: dict | None, history: list[dict] | None) -> tuple[dict, dict]:
    ctx = context_for(db, scope, page)
    role = scope.role
    allowed = ACTIONS[role]["open_page"]
    hist = "\n".join(f"{h.get('role', 'user')}: {h.get('text', '')[:400]}" for h in (history or [])[-6:])
    res = get_router().generate(
        f"copilot_{role}",
        f"You are Campus OS Copilot for a {role}. Answer in 2-4 sentences using ONLY the context JSON; if the context does not "
        "contain the answer, say so. Never reveal data about other people beyond what the context includes. "
        f"Optionally propose one action {{\"type\": \"open_page\", \"args\": {{\"path\": one of {allowed}}}}}.",
        f"Context: {ctx}\nConversation so far:\n{hist}\n" + data_block("message", message[:1000]),
        CopilotOut, lambda: _fallback(role, ctx, message), cache=False)
    out = res.data.model_dump()
    act = out.get("action")
    if act and not (act.get("type") == "open_page" and (act.get("args") or {}).get("path", "").split("?")[0] in allowed
                    or re.fullmatch(r"/faculty/courses/\d+", (act.get("args") or {}).get("path", "")) and role == "faculty"):
        out["action"] = None  # never let the model invent routes or actions
    return out, res.meta()
