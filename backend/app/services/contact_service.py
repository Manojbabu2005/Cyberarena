"""
FILE: app/services/contact_service.py

PURPOSE:
    Contact form: store a message, tell the admins, and let them work through
    the inbox (new -> handled, or delete).

NOTE:
    There is no e-mail provider yet. An admin answers from their own mail
    program; the platform does not send the reply, and says so on the screen.
"""
from sqlalchemy import func

from app.errors import ApiError
from app.extensions import db
from app.models import ContactMessage, ContactStatus, ContactSubject, NotificationType
from app.services import audit_service, notification_service
from app.utils.time import utcnow

LINK = "/app/admin/messages"


def submit(data: dict) -> None:
    db.session.add(ContactMessage(**data))
    # The notification names the topic only: personal data stays in the inbox.
    notification_service.notify_admins(
        NotificationType.CONTACT_MESSAGE, "New contact message", ContactSubject.LABELS[data["subject"]], LINK)
    db.session.commit()


def list_messages(status: str | None = None, page: int = 1, per_page: int = 20) -> dict:
    query = db.select(ContactMessage)
    if status:
        query = query.where(ContactMessage.status == status)
    total = db.session.execute(db.select(func.count()).select_from(query.order_by(None).subquery())).scalar_one()
    new = db.session.execute(
        db.select(func.count(ContactMessage.id)).where(ContactMessage.status == ContactStatus.NEW)).scalar_one()
    rows = db.session.execute(
        query.order_by(ContactMessage.created_at.desc(), ContactMessage.id.desc()).offset((page - 1) * per_page).limit(per_page)
    ).scalars()
    return {
        "items": [m.to_dict() for m in rows],
        "new_count": new,
        "pagination": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page},
    }


def _get(message_id: int) -> ContactMessage:
    message = db.session.get(ContactMessage, message_id)
    if message is None:
        raise ApiError(404, "not_found", "Message not found.")
    return message


def set_status(admin, message_id: int, status: str) -> dict:
    message = _get(message_id)
    if message.status != status:
        handled = status == ContactStatus.HANDLED
        message.status = status
        message.handled_by_id = admin.id if handled else None
        message.handled_at = utcnow() if handled else None
        audit_service.record(f"contact.{status}", actor_id=admin.id, target_type="contact_message", target_id=message.id)
        db.session.commit()
    return message.to_dict()


def delete(admin, message_id: int) -> None:
    message = _get(message_id)
    db.session.delete(message)
    audit_service.record("contact.deleted", actor_id=admin.id, target_type="contact_message", target_id=message_id)
    db.session.commit()
