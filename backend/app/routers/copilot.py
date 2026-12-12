from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ..authz.scope import Scope, any_role
from ..db import get_db
from ..services import copilot as CP

router = APIRouter(prefix="/api/copilot", tags=["copilot"])


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    page: dict | None = None
    history: list[dict] = Field(default_factory=list, max_length=12)


@router.post("/chat")
def chat(body: ChatIn, scope: Scope = Depends(any_role), db: Session = Depends(get_db)) -> dict:
    out, meta = CP.chat(db, scope, body.message, body.page, body.history)
    return {**out, "ai": meta}
