"""
FILE: app/schemas/analytics.py

PURPOSE:
    Query-string validation for /api/v1/analytics (Phase 7).
"""
from marshmallow import EXCLUDE, Schema, fields, validate

from app.services.analytics_service import LEARNER_STATUSES


class PeriodSchema(Schema):
    class Meta:
        unknown = EXCLUDE

    days = fields.Integer(load_default=30, validate=validate.OneOf([7, 30, 90, 365]))
    utc_offset_minutes = fields.Integer(load_default=0, validate=validate.Range(min=-720, max=840))


class LearnerQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    search = fields.String(load_default=None, validate=validate.Length(max=100))
    status = fields.String(load_default=None, validate=validate.OneOf(LEARNER_STATUSES))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))
