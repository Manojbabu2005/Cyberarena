"""
FILE: app/schemas/ctf.py

PURPOSE:
    Validation for the CTF API (Phase 5). Request bodies reject unknown
    fields (RAISE) so, for example, a student cannot send ``points`` with a
    flag submission; query strings ignore unknown parameters (EXCLUDE).

CONNECTIONS:
    api/ctf/routes.py, api/manage/challenge_routes.py.
"""
from marshmallow import EXCLUDE, Schema, fields, validate

from app.models import CtfCategory, Difficulty
from app.schemas.learning import _Strict

CATEGORIES = list(CtfCategory.LABELS)
DIFFICULTIES = [d.value for d in Difficulty]


class ChallengeQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    category = fields.String(load_default=None, validate=validate.OneOf(CATEGORIES))
    difficulty = fields.String(load_default=None, validate=validate.OneOf(DIFFICULTIES))
    status = fields.String(load_default=None, validate=validate.OneOf(["solved", "unsolved"]))
    search = fields.String(load_default=None, validate=validate.Length(max=100))


class HistoryQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=20, validate=validate.Range(min=1, max=100))


class LeaderboardQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    period = fields.String(load_default="all", validate=validate.OneOf(["all", "weekly"]))
    limit = fields.Integer(load_default=50, validate=validate.Range(min=1, max=100))


class FlagSubmissionSchema(_Strict):
    flag = fields.String(required=True, validate=validate.Length(min=1, max=200))


class HintSchema(_Strict):
    content = fields.String(required=True, validate=validate.Length(min=1, max=2000))
    cost = fields.Integer(load_default=0, validate=validate.Range(min=0, max=1000))


class ChallengeSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=3, max=160))
    summary = fields.String(load_default="", validate=validate.Length(max=300))
    description = fields.String(load_default="", validate=validate.Length(max=20000))
    category = fields.String(required=True, validate=validate.OneOf(CATEGORIES))
    difficulty = fields.String(load_default="beginner", validate=validate.OneOf(DIFFICULTIES))
    points = fields.Integer(load_default=100, validate=validate.Range(min=10, max=1000))
    # Write-only. Never echoed back; omit on edit to keep the current flag.
    flag = fields.String(load_default=None, validate=validate.Length(min=4, max=200))
    flag_case_sensitive = fields.Boolean(load_default=True)
    hints = fields.List(fields.Nested(HintSchema), load_default=list, validate=validate.Length(max=10))


class ChallengeUpdateSchema(ChallengeSchema):
    """PATCH: every field optional; hints are managed through their own routes."""

    class Meta:
        exclude = ("hints",)
