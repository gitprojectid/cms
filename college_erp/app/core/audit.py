"""Audit logging helpers."""
import json

from flask import request, session

from app.extensions import db
from app.models.identity import AuditLog


def log_action(action: str, entity: str | None = None, entity_id=None,
               description: str | None = None, changes: dict | None = None,
               user_id: int | None = None, commit: bool = True) -> AuditLog:
    entry = AuditLog(
        user_id=user_id or session.get("user_id"),
        action=action,
        entity=entity,
        entity_id=str(entity_id) if entity_id is not None else None,
        description=description,
        changes=json.dumps(changes, default=str) if changes else None,
        ip_address=request.remote_addr if request else None,
        user_agent=(request.user_agent.string[:255] if request and request.user_agent else None),
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry
