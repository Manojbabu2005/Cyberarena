"""
FILE: app/schemas/gamification.py
PURPOSE: Input checks for achievements, certificates and announcements (Phase 8).
"""
from marshmallow import EXCLUDE, Schema, fields, pre_load, validate

from app.models import Audience, BadgeCategory, Metric
from app.schemas.learning import _Strict

_not_blank = validate.Regexp(r"(?s).*\S", error="This cannot be empty.")


class _Trimmed(_Strict):
    @pre_load
    def trim(self, data, **_):
        return {k: v.strip() if isinstance(v, str) else v for k, v in data.items()} if isinstance(data, dict) else data


class AchievementSchema(_Trimmed):
    title = fields.String(required=True, validate=validate.Length(min=3, max=80))
    description = fields.String(required=True, validate=validate.Length(min=3, max=300))
    category = fields.String(required=True, validate=validate.OneOf(list(BadgeCategory.LABELS)))
    metric = fields.String(required=True, validate=validate.OneOf(list(Metric.LABELS)))
    threshold = fields.Integer(required=True, strict=True, validate=validate.Range(min=1, max=100000))
    points = fields.Integer(load_default=0, strict=True, validate=validate.Range(min=0, max=1000))
    is_active = fields.Boolean(load_default=True)


class AnnouncementSchema(_Trimmed):
    title = fields.String(required=True, validate=validate.Length(min=3, max=140))
    body = fields.String(required=True, validate=[validate.Length(max=5000), _not_blank])
    audience = fields.String(required=True, validate=validate.OneOf(list(Audience.LABELS)))
    course_id = fields.Integer(load_default=None, allow_none=True)
    expires_at = fields.AwareDateTime(load_default=None, allow_none=True, default_timezone=None)


class RevokeSchema(_Trimmed):
    reason = fields.String(required=True, validate=[validate.Length(max=300), _not_blank])


class CertificateQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    search = fields.String(load_default=None, validate=validate.Length(max=100))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=50))
