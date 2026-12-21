"""
FILE: app/services/audit_service.py

PURPOSE:
    ``record(...)`` adds an AuditLog row for a security-relevant event.

DESIGN NOTE:
    It only *adds* the row to the current session; the calling service
    commits, so the audit entry is saved atomically with the change it
    describes (both succeed or both roll back).
"""
from flask import has_request_context, request

from app.extensions import db
from app.models import AuditLog


def record(action: str, *, actor_id=None, target_type=None, target_id=None, details=None) -> AuditLog:
    entry = AuditLog(
        action=action,
        actor_id=actor_id,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        details=details or {},
    )
    if has_request_context():
        entry.ip_address = (request.remote_addr or "")[:45] or None
        entry.user_agent = (request.headers.get("User-Agent") or "")[:255] or None
    db.session.add(entry)
    return entry
