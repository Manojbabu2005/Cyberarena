"""
FILE: app/schemas/account.py

PURPOSE:
    Validation for /api/v1/me (dashboard, profile, notifications).
    Unknown fields are rejected (RAISE) on bodies so a client cannot slip in
    fields such as "roles" or "email"; query strings use EXCLUDE.
"""
from marshmallow import EXCLUDE, RAISE, Schema, fields, validate

from app.models import NotificationType


class DashboardQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    # Minutes east of UTC (India = 330). Real offsets range from -12:00 to +14:00.
    # Left out: the last one the learner's browser reported is used.
    utc_offset_minutes = fields.Integer(load_default=None, validate=validate.Range(min=-720, max=840))


class ProfileUpdateSchema(Schema):
    class Meta:
        unknown = RAISE

    full_name = fields.String(validate=validate.Length(min=2, max=120))
    bio = fields.String(validate=validate.Length(max=1000))
    skills = fields.List(fields.String(validate=validate.Length(min=1, max=40)), validate=validate.Length(max=20))
    is_public = fields.Boolean()
    show_on_leaderboard = fields.Boolean()


class NotificationQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    unread_only = fields.Boolean(load_default=False)
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=50))


class NotificationReadSchema(Schema):
    class Meta:
        unknown = RAISE

    read = fields.Boolean(load_default=True)


class NotificationPreferencesSchema(Schema):
    class Meta:
        unknown = RAISE

    preferences = fields.Dict(
        keys=fields.String(validate=validate.OneOf(list(NotificationType.TYPES))),
        values=fields.Boolean(),
        required=True,
    )
