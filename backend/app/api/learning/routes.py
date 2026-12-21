"""
FILE: app/api/learning/routes.py

PURPOSE:
    Endpoints a logged-in learner uses inside courses. Any authenticated
    user may learn (instructors and admins are learners too); access to a
    specific lesson is decided by learning_service (enrolment / staff preview).

ENDPOINTS (/api/v1/learning):
    POST /courses/<slug>/enroll        enrol (idempotent)
    POST /paths/<slug>/enroll          enrol in a path and all its courses
    GET  /enrollments                  my courses with progress
    GET  /paths                        my learning paths with progress
    GET  /resume                       where to continue learning
    GET  /courses/<slug>               course outline with my completion flags
    GET  /lessons/<id>                 lesson content (records "last opened")
    POST /lessons/<id>/complete        mark complete (409 quiz_required if quiz not passed)
    GET  /quizzes/<id>                 questions without answers + my attempt summary
    POST /quizzes/<id>/attempts        {"answers": {"<question_id>": [option_id, ...]}}
    GET  /quizzes/<id>/attempts        my attempt history
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.extensions import limiter
from app.schemas.learning import QuizSubmissionSchema
from app.security.decorators import auth_required
from app.services import learning_service, quiz_service
from app.utils.responses import success

learning_bp = Blueprint("learning", __name__, url_prefix="/learning")


@learning_bp.post("/courses/<string:slug>/enroll")
@auth_required
def enroll(slug):
    result = learning_service.enroll(current_user, slug)
    return success(result, "Enrolled." if result["created"] else "Already enrolled.", 201 if result["created"] else 200)


@learning_bp.post("/paths/<string:slug>/enroll")
@auth_required
def enroll_path(slug):
    return success({"learning_path": learning_service.enroll_path(current_user, slug)}, "Enrolled in learning path.")


@learning_bp.get("/enrollments")
@auth_required
def enrollments():
    return success({"courses": learning_service.my_enrollments(current_user)})


@learning_bp.get("/paths")
@auth_required
def my_paths():
    return success({"learning_paths": learning_service.my_paths(current_user)})


@learning_bp.get("/resume")
@auth_required
def resume():
    return success({"resume": learning_service.resume(current_user)})


@learning_bp.get("/courses/<string:slug>")
@auth_required
def outline(slug):
    return success({"course": learning_service.course_outline(current_user, slug)})


@learning_bp.get("/lessons/<int:lesson_id>")
@auth_required
def lesson(lesson_id):
    return success({"lesson": learning_service.get_lesson(current_user, lesson_id)})


@learning_bp.post("/lessons/<int:lesson_id>/complete")
@auth_required
def complete(lesson_id):
    return success({"enrollment": learning_service.complete_lesson(current_user, lesson_id)}, "Lesson completed.")


@learning_bp.get("/quizzes/<int:quiz_id>")
@auth_required
def quiz(quiz_id):
    return success({"quiz": quiz_service.get_quiz(current_user, quiz_id)})


@learning_bp.post("/quizzes/<int:quiz_id>/attempts")
@auth_required
@limiter.limit("20 per minute")
def submit(quiz_id):
    data = QuizSubmissionSchema().load(request.get_json(silent=True) or {})
    result = quiz_service.submit_attempt(current_user, quiz_id, data["answers"])
    return success(result, "Quiz passed." if result["attempt"]["passed"] else "Quiz submitted.", 201)


@learning_bp.get("/quizzes/<int:quiz_id>/attempts")
@auth_required
def attempts(quiz_id):
    return success({"attempts": quiz_service.list_attempts(current_user, quiz_id)})
