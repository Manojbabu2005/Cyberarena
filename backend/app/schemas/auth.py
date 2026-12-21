"""
FILE: app/schemas/auth.py

PURPOSE:
    Validates JSON bodies of the /auth endpoints before any business logic runs.

WHY marshmallow:
    Declarative rules (types, lengths, e-mail format) in one place, and a
    structured error dict ({"field": ["message"]}) the frontend can show
    next to each input.

``unknown = RAISE``:
    Unexpected fields are rejected. In particular a client cannot sneak
    ``"role": "admin"`` into the registration body — it gets a 422.
"""
from marshmallow import RAISE, Schema, ValidationError, fields, validate, validates_schema

from app.security.passwords import MAX_LENGTH


class _StrictSchema(Schema):
    class Meta:
        unknown = RAISE


_email = fields.Email(required=True, validate=validate.Length(max=255))
_password = fields.String(required=True, load_only=True, validate=validate.Length(min=1, max=MAX_LENGTH))


class RegisterSchema(_StrictSchema):
    full_name = fields.String(required=True, validate=validate.Length(min=2, max=120))
    email = _email
    password = _password
    confirm_password = fields.String(required=True, load_only=True)

    @validates_schema(skip_on_field_errors=False)
    def passwords_match(self, data, **kwargs):
        if data.get("password") != data.get("confirm_password"):
            raise ValidationError("Passwords do not match.", field_name="confirm_password")


class LoginSchema(_StrictSchema):
    email = _email
    password = _password
    remember = fields.Boolean(load_default=False)


class EmailOnlySchema(_StrictSchema):
    email = _email


class TokenSchema(_StrictSchema):
    token = fields.String(required=True, validate=validate.Length(min=10, max=200))


class ResetPasswordSchema(_StrictSchema):
    token = fields.String(required=True, validate=validate.Length(min=10, max=200))
    password = _password
    confirm_password = fields.String(required=True, load_only=True)

    @validates_schema(skip_on_field_errors=False)
    def passwords_match(self, data, **kwargs):
        if data.get("password") != data.get("confirm_password"):
            raise ValidationError("Passwords do not match.", field_name="confirm_password")


class ChangePasswordSchema(_StrictSchema):
    current_password = _password
    new_password = _password
    confirm_password = fields.String(required=True, load_only=True)

    @validates_schema(skip_on_field_errors=False)
    def passwords_match(self, data, **kwargs):
        if data.get("new_password") != data.get("confirm_password"):
            raise ValidationError("Passwords do not match.", field_name="confirm_password")
