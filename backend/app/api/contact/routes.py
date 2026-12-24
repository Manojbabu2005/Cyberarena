"""
FILE: app/api/contact/routes.py

PURPOSE:
    POST   /contact                       public contact form
    GET    /admin/contact-messages        admin inbox  ?status=&page=&per_page=
    PATCH  /admin/contact-messages/<id>   {"status": "new" | "handled"}
    DELETE /admin/contact-messages/<id>   delete for good

SECURITY:
    Anyone may write, so the form has a strict limit per IP address. Only
    admins may read. CONNECTIONS: services/contact_service.py.
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import limiter
from app.schemas.contact import ContactQuerySchema, ContactSchema, ContactStatusSchema
from app.security.decorators import roles_required
from app.services import contact_service
from app.utils.responses import success

contact_bp = Blueprint("contact", __name__)


def _body(schema):
    return schema.load(request.get_json(silent=True) or {})


@contact_bp.post("/contact")
@limiter.limit("5 per minute; 30 per hour")
def send_message():
    contact_service.submit(_body(ContactSchema()))
    return success(None, "Message sent.", 201)


@contact_bp.get("/admin/contact-messages")
@roles_required("admin")
def list_messages():
    return success(contact_service.list_messages(**ContactQuerySchema().load(request.args)))


@contact_bp.patch("/admin/contact-messages/<int:message_id>")
@roles_required("admin")
def set_status(message_id):
    status = _body(ContactStatusSchema())["status"]
    return success({"message": contact_service.set_status(current_user, message_id, status)}, "Message updated.")


@contact_bp.delete("/admin/contact-messages/<int:message_id>")
@roles_required("admin")
def delete_message(message_id):
    contact_service.delete(current_user, message_id)
    return success(None, "Message deleted.")
