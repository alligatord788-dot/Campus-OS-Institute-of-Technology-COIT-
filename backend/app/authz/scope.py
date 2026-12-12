"""Single source of truth for data isolation (BLUEPRINT §6).

Faculty and student routers must resolve a Scope and pass it to every query.
Out-of-scope objects raise 404 (not 403) so their existence is not revealed.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Admin, Application, Enrollment, Faculty, Opportunity, Student, TeachingAssignment, User
from ..security import COOKIE_NAME, decode_token


@dataclass
class Principal:
    user_id: int
    role: str
    pid: int  # admins.id / faculty.id / students.id
    name: str = ""


@dataclass
class Scope:
    principal: Principal
    offering_ids: set[int] = field(default_factory=set)
    student_ids: set[int] = field(default_factory=set)
    posting_ids: set[int] = field(default_factory=set)
    all_access: bool = False

    @property
    def role(self) -> str:
        return self.principal.role

    def can_offering(self, offering_id: int) -> bool:
        return self.all_access or offering_id in self.offering_ids

    def can_student(self, student_id: int) -> bool:
        return self.all_access or student_id in self.student_ids


NOT_FOUND = HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


def _token_from(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return request.cookies.get(COOKIE_NAME)


def get_principal(request: Request, db: Session = Depends(get_db)) -> Principal:
    token = _token_from(request)
    claims = decode_token(token) if token else None
    if not claims:
        raise HTTPException(status_code=401, detail="Sign in required")
    user = db.get(User, int(claims["sub"]))
    if not user or user.role != claims.get("role"):
        raise HTTPException(status_code=401, detail="Sign in required")
    return Principal(user_id=user.id, role=user.role, pid=int(claims["pid"]), name=user.name)


def resolve_scope(db: Session, p: Principal) -> Scope:
    s = Scope(principal=p)
    if p.role == "admin":
        s.all_access = True
    elif p.role == "faculty":
        s.offering_ids = set(db.scalars(select(TeachingAssignment.offering_id).where(TeachingAssignment.faculty_id == p.pid)))
        if s.offering_ids:
            s.student_ids = set(db.scalars(select(Enrollment.student_id).where(Enrollment.offering_id.in_(s.offering_ids))))
        s.posting_ids = set(db.scalars(select(Opportunity.id).where(
            Opportunity.posted_by_role == "faculty", Opportunity.posted_by_id == p.pid)))
        if s.posting_ids:
            s.student_ids |= set(db.scalars(select(Application.student_id).where(Application.opportunity_id.in_(s.posting_ids))))
    elif p.role == "student":
        s.student_ids = {p.pid}
        s.offering_ids = set(db.scalars(select(Enrollment.offering_id).where(Enrollment.student_id == p.pid)))
    return s


def require_role(*roles: str):
    def dep(p: Principal = Depends(get_principal), db: Session = Depends(get_db)) -> Scope:
        if p.role not in roles:
            raise HTTPException(status_code=403, detail="This area is not available for your role")
        return resolve_scope(db, p)
    return dep


def any_role(p: Principal = Depends(get_principal), db: Session = Depends(get_db)) -> Scope:
    return resolve_scope(db, p)


def require_offering(scope: Scope, offering_id: int) -> None:
    if not scope.can_offering(offering_id):
        raise NOT_FOUND


def require_student(scope: Scope, student_id: int) -> None:
    if not scope.can_student(student_id):
        raise NOT_FOUND


def require_posting(scope: Scope, opp: Opportunity | None) -> Opportunity:
    if opp is None:
        raise NOT_FOUND
    if scope.all_access:
        return opp
    if scope.role == "faculty" and opp.id in scope.posting_ids:
        return opp
    raise NOT_FOUND


def profile_for(db: Session, user: User) -> int:
    model = {"admin": Admin, "faculty": Faculty, "student": Student}[user.role]
    pid = db.scalar(select(model.id).where(model.user_id == user.id))
    if pid is None:
        raise HTTPException(status_code=500, detail="Profile missing")
    return pid
