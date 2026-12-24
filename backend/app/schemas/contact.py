"""
FILE: app/schemas/contact.py
PURPOSE: Input checks for the public contact form and the admin inbox.
"""
from marshmallow import EXCLUDE, Schema, fields, validate

from app.models import ContactStatus, ContactSubject
from app.schemas.gamification import _Trimmed


class ContactSchema(_Trimmed):
    name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    email = fields.Email(required=True, validate=validate.Length(max=255))
    subject = fields.String(load_default="general", validate=validate.OneOf(list(ContactSubject.LABELS)))
    message = fields.String(required=True, validate=validate.Length(min=10, max=4000))


class ContactStatusSchema(_Trimmed):
    status = fields.String(required=True, validate=validate.OneOf(ContactStatus.ALL))


class ContactQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(load_default=None, validate=validate.OneOf(ContactStatus.ALL))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=50))
