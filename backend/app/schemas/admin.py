"""
FILE: app/schemas/admin.py

PURPOSE:
    Validation for admin user-management requests and list query strings.
"""
from marshmallow import EXCLUDE, RAISE, Schema, fields, validate

from app.models import RoleName

ROLE_CHOICES = [r.value for r in RoleName]


class SetRolesSchema(Schema):
    class Meta:
        unknown = RAISE

    roles = fields.List(fields.String(validate=validate.OneOf(ROLE_CHOICES)), required=True, validate=validate.Length(min=1))


class SetStatusSchema(Schema):
    class Meta:
        unknown = RAISE

    is_active = fields.Boolean(required=True)


class UserListQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    search = fields.String(load_default=None, validate=validate.Length(max=100))
    role = fields.String(load_default=None, validate=validate.OneOf(ROLE_CHOICES))
    status = fields.String(load_default=None, validate=validate.OneOf(["active", "inactive"]))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))


class AuditQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    action = fields.String(load_default=None, validate=validate.Length(max=64))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=50, validate=validate.Range(min=1, max=200))
