"""
FILE: app/api/catalog/routes.py

PURPOSE:
    Public catalogue (no login required). Logged-in callers additionally
    get their enrolment/progress embedded in each item.

ENDPOINTS (/api/v1/catalog):
    GET /categories
    GET /stats                how much is published (home page)
    GET /courses              ?search=&category=&difficulty=&sort=newest|title|difficulty&page=&per_page=
    GET /courses/<slug>       course detail + syllabus (titles only)
    GET /learning-paths       ?search=&category=&difficulty=
    GET /learning-paths/<slug>
"""
from flask import Blueprint, request

from app.schemas.learning import CourseQuerySchema, PathQuerySchema
from app.security.decorators import optional_user
from app.services import catalog_service
from app.utils.responses import success

catalog_bp = Blueprint("catalog", __name__, url_prefix="/catalog")


@catalog_bp.get("/categories")
def categories():
    return success({"categories": catalog_service.list_categories()})


@catalog_bp.get("/stats")
def stats():
    return success({"stats": catalog_service.public_stats()})


@catalog_bp.get("/courses")
def courses():
    params = CourseQuerySchema().load(request.args)
    return success(catalog_service.list_courses(**params, viewer=optional_user()))


@catalog_bp.get("/courses/<string:slug>")
def course(slug):
    return success({"course": catalog_service.course_detail(slug, optional_user())})


@catalog_bp.get("/learning-paths")
def paths():
    params = PathQuerySchema().load(request.args)
    return success({"learning_paths": catalog_service.list_paths(**params, viewer=optional_user())})


@catalog_bp.get("/learning-paths/<string:slug>")
def path(slug):
    return success({"learning_path": catalog_service.path_detail(slug, optional_user())})
