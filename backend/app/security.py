"""Password hashing and session tokens."""
from __future__ import annotations

import time

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from .config import settings

_ph = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1)
TOKEN_TTL_S = 8 * 3600
COOKIE_NAME = "cos_session"


def hash_password(raw: str) -> str:
    return _ph.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, raw)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def issue_token(user_id: int, role: str, profile_id: int) -> str:
    now = int(time.time())
    payload = {"sub": str(user_id), "role": role, "pid": profile_id, "iat": now, "exp": now + TOKEN_TTL_S}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
