"""
FILE: app/api/analytics/routes.py

PURPOSE:
    Read-only statistics (/api/v1/analytics, Phase 7).

ENDPOINTS:
  Instructor or admin (own content; a foreign course answers 404)
    GET /instructor/overview                 ?days=7|30|90|365&utc_offset_minutes=
    GET /courses/<id>                        ?days=
    GET /courses/<id>/learners               ?search=&status=&page=&per_page=
    GET /courses/<id>/learners/<user_id>
  Admin only
    GET /admin/overview                      ?days=
    GET /admin/reports/<name>                courses, challenges, labs, students, instructors, growth, activity
    GET /admin/reports/<name>/csv            every row as a file; recorded in the audit log
"""
from flask import Blueprint, Response, request
from flask_jwt_extended import current_user

from app.extensions import limiter
from app.schemas.analytics import LearnerQuerySchema, PeriodSchema
from app.security.decorators import roles_required
from app.services import analytics_service as A
from app.utils.responses import success
from app.utils.time import utcnow

analytics_bp = Blueprint("analytics", __name__, url_prefix="/analytics")
STAFF = ("instructor", "admin")


def _period():
    params = PeriodSchema().load(request.args)
    return params["days"], params["utc_offset_minutes"]


@analytics_bp.get("/instructor/overview")
@roles_required(*STAFF)
def instructor_overview():
    return success({"overview": A.instructor_overview(current_user, *_period())})


@analytics_bp.get("/courses/<int:course_id>")
@roles_required(*STAFF)
def course(course_id):
    return success({"analytics": A.course_analytics(current_user, course_id, *_period())})


@analytics_bp.get("/courses/<int:course_id>/learners")
@roles_required(*STAFF)
def learners(course_id):
    return success(A.course_learners(current_user, course_id, **LearnerQuerySchema().load(request.args)))


@analytics_bp.get("/courses/<int:course_id>/learners/<int:user_id>")
@roles_required(*STAFF)
def learner(course_id, user_id):
    return success({"learner": A.learner_detail(current_user, course_id, user_id)})


@analytics_bp.get("/admin/overview")
@roles_required("admin")
def admin_overview():
    return success({"overview": A.admin_overview(*_period())})


@analytics_bp.get("/admin/retention")
@roles_required("admin")
def retention():
    return success({"retention": A.retention()})


@analytics_bp.get("/admin/reports/<string:name>")
@roles_required("admin")
def report(name):
    return success({"report": A.report(name)})


@analytics_bp.get("/admin/reports/<string:name>/csv")
@roles_required("admin")
@limiter.limit("20 per minute")
def report_csv(name):
    text = A.report_csv(current_user, name)
    filename = f"cyberarena-{name}-{utcnow():%Y-%m-%d}.csv"
    return Response(text, mimetype="text/csv", headers={
        "Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})
