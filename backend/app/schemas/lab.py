"""
FILE: app/schemas/lab.py

PURPOSE:
    Validation for the labs API (Phase 6). Bodies reject unknown fields, so a
    client can never send an image, a command or a container id.

CONNECTIONS:
    api/labs/routes.py, api/manage/lab_routes.py.
"""
from marshmallow import EXCLUDE, Schema, fields, validate

from app.labs.templates import MAX_CPU_MILLIS, MAX_DURATION_MINUTES, MAX_MEMORY_MB, MIN_MEMORY_MB, TEMPLATES
from app.models import Difficulty, LabCategory
from app.schemas.learning import _Strict

CATEGORIES = list(LabCategory.LABELS)
DIFFICULTIES = [d.value for d in Difficulty]


class LabQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    category = fields.String(load_default=None, validate=validate.OneOf(CATEGORIES))
    difficulty = fields.String(load_default=None, validate=validate.OneOf(DIFFICULTIES))
    status = fields.String(load_default=None, validate=validate.OneOf(["not_started", "in_progress", "attempted", "completed"]))
    search = fields.String(load_default=None, validate=validate.Length(max=100))


class SessionQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    lab = fields.String(load_default=None, validate=validate.Length(max=160))


class EmptySchema(_Strict):
    """For actions without parameters: anything sent is an error."""


class AnswerSchema(_Strict):
    answer = fields.String(required=True, validate=validate.Length(min=1, max=200))


class LabTaskSchema(_Strict):
    id = fields.Integer(load_default=None, allow_none=True)
    title = fields.String(required=True, validate=validate.Length(min=3, max=160))
    instructions = fields.String(load_default="", validate=validate.Length(max=5000))
    hint = fields.String(load_default="", validate=validate.Length(max=2000))
    points = fields.Integer(load_default=10, validate=validate.Range(min=0, max=100))
    # Write-only fixed answer, or the name of a per-session flag of the template.
    answer = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=200))
    token_key = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=40))


class LabSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=3, max=160))
    summary = fields.String(load_default="", validate=validate.Length(max=300))
    description = fields.String(load_default="", validate=validate.Length(max=20000))
    objectives = fields.List(fields.String(validate=validate.Length(min=1, max=200)), load_default=list, validate=validate.Length(max=12))
    prerequisites = fields.String(load_default="", validate=validate.Length(max=2000))
    instructions = fields.String(load_default="", validate=validate.Length(max=20000))
    category = fields.String(required=True, validate=validate.OneOf(CATEGORIES))
    difficulty = fields.String(load_default="beginner", validate=validate.OneOf(DIFFICULTIES))
    estimated_minutes = fields.Integer(load_default=30, validate=validate.Range(min=5, max=MAX_DURATION_MINUTES))
    template_key = fields.String(required=True, validate=validate.OneOf(list(TEMPLATES)))
    duration_minutes = fields.Integer(load_default=60, validate=validate.Range(min=5, max=MAX_DURATION_MINUTES))
    cpu_millis = fields.Integer(load_default=500, validate=validate.Range(min=100, max=MAX_CPU_MILLIS))
    memory_mb = fields.Integer(load_default=128, validate=validate.Range(min=MIN_MEMORY_MB, max=MAX_MEMORY_MB))
    course_id = fields.Integer(load_default=None, allow_none=True)
    tasks = fields.List(fields.Nested(LabTaskSchema), load_default=list, validate=validate.Length(max=20))
