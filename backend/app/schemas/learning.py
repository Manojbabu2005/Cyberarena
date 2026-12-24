"""
FILE: app/schemas/learning.py

PURPOSE:
    Request validation for the catalogue, learning and authoring endpoints.

NOTABLE RULES:
    * Lesson video URLs must be YouTube or Vimeo links (anything else could
      embed an arbitrary website in our pages).
    * Resource and cover-image URLs must be http(s) — no javascript: / data: URLs.
    * Update schemas are loaded with ``partial=True`` so clients send only the
      fields they change.
"""
from marshmallow import EXCLUDE, RAISE, Schema, ValidationError, fields, validate, validates

from app.models import ContentStatus, Difficulty, QuestionType
from app.utils.content import is_http_url, video_embed_url

DIFFICULTIES = [d.value for d in Difficulty]
STATUSES = [s.value for s in ContentStatus]


class _Strict(Schema):
    class Meta:
        unknown = RAISE


def _http_url(value):
    if value and not is_http_url(value):
        raise ValidationError("Must be an http(s) URL.")


# --------------------------------------------------------------------------- query strings
class CourseQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    search = fields.String(load_default=None, validate=validate.Length(max=100))
    category = fields.String(load_default=None, validate=validate.Length(max=64))
    difficulty = fields.String(load_default=None, validate=validate.OneOf(DIFFICULTIES))
    sort = fields.String(load_default="newest", validate=validate.OneOf(["newest", "title", "difficulty"]))
    page = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100_000))
    per_page = fields.Integer(load_default=12, validate=validate.Range(min=1, max=50))


class PathQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    search = fields.String(load_default=None, validate=validate.Length(max=100))
    category = fields.String(load_default=None, validate=validate.Length(max=64))
    difficulty = fields.String(load_default=None, validate=validate.OneOf(DIFFICULTIES))


class ManageQuerySchema(Schema):
    class Meta:
        unknown = EXCLUDE

    status = fields.String(load_default=None, validate=validate.OneOf(STATUSES))


# --------------------------------------------------------------------------- learner
class QuizSubmissionSchema(_Strict):
    answers = fields.Dict(keys=fields.String(), values=fields.List(fields.Integer(), validate=validate.Length(max=20)), required=True)


# --------------------------------------------------------------------------- authoring
class CourseSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=3, max=160))
    summary = fields.String(load_default="", validate=validate.Length(max=300))
    description = fields.String(load_default="", validate=validate.Length(max=20000))
    prerequisites = fields.String(load_default="", validate=validate.Length(max=5000))
    difficulty = fields.String(load_default="beginner", validate=validate.OneOf(DIFFICULTIES))
    category_id = fields.Integer(load_default=None, allow_none=True)
    instructor_id = fields.Integer(load_default=None, allow_none=True)
    estimated_minutes = fields.Integer(load_default=0, validate=validate.Range(min=0, max=100000))
    cover_image_url = fields.String(load_default=None, allow_none=True, validate=[validate.Length(max=500), _http_url])


class ModuleSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=1, max=160))
    description = fields.String(load_default="", validate=validate.Length(max=5000))
    position = fields.Integer(load_default=None, allow_none=True, validate=validate.Range(min=0))


class ModuleOrderSchema(_Strict):
    id = fields.Integer(required=True)
    lesson_ids = fields.List(fields.Integer(), required=True, validate=validate.Length(max=500))


class StructureSchema(_Strict):
    modules = fields.List(fields.Nested(ModuleOrderSchema), required=True, validate=validate.Length(max=200))


class LessonSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=1, max=160))
    content = fields.String(load_default="", validate=validate.Length(max=100000))
    video_url = fields.String(load_default=None, allow_none=True, validate=validate.Length(max=500))
    estimated_minutes = fields.Integer(load_default=5, validate=validate.Range(min=0, max=1000))
    position = fields.Integer(load_default=None, allow_none=True, validate=validate.Range(min=0))
    module_id = fields.Integer()

    @validates("video_url")
    def _video(self, value, **kwargs):
        if value and video_embed_url(value) is None:
            raise ValidationError("Only YouTube or Vimeo video links are supported.")


class ResourceSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=1, max=160))
    url = fields.String(required=True, validate=[validate.Length(max=500), _http_url])
    resource_type = fields.String(load_default="link", validate=validate.OneOf(["link", "download", "image"]))


class OptionSchema(_Strict):
    text = fields.String(required=True, validate=validate.Length(min=1, max=500))
    is_correct = fields.Boolean(required=True)


class QuestionSchema(_Strict):
    prompt = fields.String(required=True, validate=validate.Length(min=3, max=2000))
    question_type = fields.String(required=True, validate=validate.OneOf([q.value for q in QuestionType]))
    explanation = fields.String(load_default="", validate=validate.Length(max=2000))
    points = fields.Integer(load_default=1, validate=validate.Range(min=1, max=100))
    options = fields.List(fields.Nested(OptionSchema), required=True, validate=validate.Length(min=2, max=8))


class QuizSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=1, max=160))
    pass_percentage = fields.Integer(load_default=70, validate=validate.Range(min=1, max=100))
    max_attempts = fields.Integer(load_default=None, allow_none=True, validate=validate.Range(min=1, max=100))
    questions = fields.List(fields.Nested(QuestionSchema), required=True, validate=validate.Length(min=1, max=50))


class ReviewSchema(_Strict):
    decision = fields.String(required=True, validate=validate.OneOf(["approve", "reject"]))
    note = fields.String(load_default="", validate=validate.Length(max=2000))


class NoteSchema(_Strict):
    note = fields.String(load_default="", validate=validate.Length(max=2000))


class CategorySchema(_Strict):
    name = fields.String(required=True, validate=validate.Length(min=2, max=80))


class PathSchema(_Strict):
    title = fields.String(required=True, validate=validate.Length(min=3, max=160))
    summary = fields.String(load_default="", validate=validate.Length(max=300))
    description = fields.String(load_default="", validate=validate.Length(max=20000))
    difficulty = fields.String(load_default="beginner", validate=validate.OneOf(DIFFICULTIES))
    category_id = fields.Integer(load_default=None, allow_none=True)


class PathCoursesSchema(_Strict):
    course_ids = fields.List(fields.Integer(), required=True, validate=validate.Length(max=50))


class PathStatusSchema(_Strict):
    publish = fields.Boolean(required=True)
