from __future__ import annotations

from sqlalchemy.orm import Session

from ..authz.scope import Scope
from ..models import ActivityLog, AuditLog
from datetime import date


def audit(db: Session, scope: Scope, action: str, target_type: str, target_id, **details) -> None:
    db.add(AuditLog(actor_id=scope.principal.user_id, role=scope.role, action=action,
                    target_type=target_type, target_id=str(target_id), details_json=details))


def activity(db: Session, user_id: int, kind: str, xp: int, on: date | None = None) -> None:
    db.add(ActivityLog(user_id=user_id, kind=kind, xp=xp, occurred_on=on or date.today()))
