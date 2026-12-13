from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..authz.scope import Principal, get_principal, profile_for
from ..config import settings
from ..db import get_db
from ..models import Admin, Faculty, Student, User
from ..security import COOKIE_NAME, TOKEN_TTL_S, issue_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


def _set_cookie(resp: Response, user: User, pid: int) -> None:
    resp.set_cookie(COOKIE_NAME, issue_token(user.id, user.role, pid), max_age=TOKEN_TTL_S, httponly=True,
                    samesite="lax", secure=settings.app_env == "production", path="/")


def _me(db: Session, user: User, pid: int) -> dict:
    out = {"user_id": user.id, "name": user.name, "email": user.email, "role": user.role, "profile_id": pid,
           "is_demo": user.is_demo, "demo_mode": settings.demo_mode}
    if user.role == "student":
        s = db.get(Student, pid)
        out.update(roll_no=s.roll_no, department=s.department.name, department_code=s.department.code,
                   batch=s.batch.admission_year, semester=s.current_semester)
    elif user.role == "faculty":
        f = db.get(Faculty, pid)
        out.update(department=f.department.name, department_code=f.department.code, designation=f.designation, lab=f.lab)
    else:
        out.update(title=db.get(Admin, pid).title)
    return out


@router.post("/login")
def login(body: LoginIn, resp: Response, db: Session = Depends(get_db)) -> dict:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Email or password is incorrect")
    pid = profile_for(db, user)
    _set_cookie(resp, user, pid)
    return _me(db, user, pid)


@router.get("/demo-accounts")
def demo_accounts(db: Session = Depends(get_db)) -> dict:
    if not settings.demo_mode:
        raise HTTPException(404, "Not found")
    users = db.scalars(select(User).where(User.is_demo.is_(True))).all()
    return {"accounts": [{"role": u.role, "name": u.name} for u in sorted(users, key=lambda u: ["student", "faculty", "admin"].index(u.role))]}


@router.post("/demo/{role}")
def demo_login(role: str, resp: Response, db: Session = Depends(get_db)) -> dict:
    if not settings.demo_mode:
        raise HTTPException(404, "Not found")
    if role not in ("student", "faculty", "admin"):
        raise HTTPException(400, "Unknown role")
    user = db.scalar(select(User).where(User.role == role, User.is_demo.is_(True)))
    if user is None:
        raise HTTPException(404, "No demo account for this role")
    pid = profile_for(db, user)
    _set_cookie(resp, user, pid)
    return _me(db, user, pid)


class RoleLoginIn(BaseModel):
    role: str
    email: str
    password: str


@router.post("/sign-in/{role}")
def role_sign_in(role: str, body: RoleLoginIn, resp: Response, db: Session = Depends(get_db)) -> dict:
    """Sign in to a portal. With real accounts the email and password must match an account of that role.
    In demonstration mode any well-formed email and a non-empty password open the sample account for the role."""
    if role not in ("student", "faculty", "admin"):
        raise HTTPException(400, "Unknown portal")
    email = body.email.strip().lower()
    if "@" not in email or "." not in email.split("@")[-1] or not body.password:
        raise HTTPException(400, "Enter an email address and a password")
    user = db.scalar(select(User).where(User.email == email))
    if user and verify_password(body.password, user.password_hash):
        if user.role != role:
            raise HTTPException(403, f"This account belongs to the {'professor' if user.role == 'faculty' else user.role} portal")
    elif settings.demo_mode:
        user = db.scalar(select(User).where(User.role == role, User.is_demo.is_(True)))
        if user is None:
            raise HTTPException(404, "No sample account for this portal")
    else:
        raise HTTPException(401, "Email or password is incorrect")
    pid = profile_for(db, user)
    _set_cookie(resp, user, pid)
    return _me(db, user, pid)


@router.post("/logout")
def logout(resp: Response) -> dict:
    resp.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(p: Principal = Depends(get_principal), db: Session = Depends(get_db)) -> dict:
    return _me(db, db.get(User, p.user_id), p.pid)
