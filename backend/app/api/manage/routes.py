"""
FILE: app/api/manage/routes.py

PURPOSE:
    Authoring API for instructors and admins (/api/v1/manage).
    @roles_required gates the route by role; authoring_service then checks
    ownership (an instructor only sees and edits their own courses).

ENDPOINTS:
  Courses (instructor or admin)
    GET    /courses                     ?status=          my courses (admin: all)
    POST   /courses                                       create (draft)
    GET    /courses/<id>                                  full tree incl. quiz answers
    PATCH  /courses/<id>                                  edit (draft/rejected for instructors)
    DELETE /courses/<id>                                  archive (soft delete)
    POST   /courses/<id>/submit         {note}            draft/rejected -> pending_review
    GET    /courses/<id>/approvals                        review history
    GET    /courses/options                               categories (admin: also instructors)
    PUT    /courses/<id>/structure      {modules: [{id, lesson_ids}]}   order of everything
    POST   /courses/<id>/modules                          add module
    PATCH  /modules/<id>   DELETE /modules/<id>
    POST   /modules/<id>/lessons                          add lesson
    PATCH  /lessons/<id>   DELETE /lessons/<id>
    POST   /lessons/<id>/resources      DELETE /resources/<id>
    POST   /lessons/<id>/files          multipart: file, title
    PUT    /lessons/<id>/quiz           DELETE /lessons/<id>/quiz
  Admin only
    POST   /courses/<id>/review         {decision: approve|reject, note}
    POST   /courses/<id>/unpublish      {note}
    POST   /categories                  {name}
    PATCH  /categories/<id>   DELETE /categories/<id>
    GET    /learning-paths    POST /learning-paths
    PATCH  /learning-paths/<id>   DELETE /learning-paths/<id>
    PUT    /learning-paths/<id>/courses {course_ids: [...]}   ordered
    POST   /learning-paths/<id>/status  {publish: true|false}
"""
from flask import Blueprint, request
from flask_jwt_extended import current_user

from app.schemas.learning import (
    CategorySchema,
    CourseSchema,
    LessonSchema,
    ManageQuerySchema,
    ModuleSchema,
    NoteSchema,
    PathCoursesSchema,
    PathSchema,
    PathStatusSchema,
    QuizSchema,
    ResourceSchema,
    ReviewSchema,
    StructureSchema,
)
from app.extensions import limiter
from app.security.decorators import roles_required
from app.services import authoring_service as A
from app.services import file_service
from app.services import lms_serializers as S
from app.utils.responses import success

manage_bp = Blueprint("manage", __name__, url_prefix="/manage")
STAFF = ("instructor", "admin")


def _body(schema, partial=False):
    return schema.load(request.get_json(silent=True) or {}, partial=partial)


def _tree(course_or_id):
    course_id = course_or_id if isinstance(course_or_id, int) else course_or_id.id
    tree = S.author_course_tree(A.get_managed_course(current_user, course_id))
    tree["approvals"] = A.approval_history(current_user, course_id)
    return tree


# --------------------------------------------------------------------------- courses
@manage_bp.get("/courses")
@roles_required(*STAFF)
def list_courses():
    params = ManageQuerySchema().load(request.args)
    return success({"courses": A.list_managed_courses(current_user, **params)})


@manage_bp.post("/courses")
@roles_required(*STAFF)
def create_course():
    course = A.create_course(current_user, _body(CourseSchema()))
    return success({"course": _tree(course)}, "Course created.", 201)


@manage_bp.get("/courses/options")
@roles_required(*STAFF)
def course_options():
    return success(A.course_options(current_user))


@manage_bp.get("/courses/<int:course_id>")
@roles_required(*STAFF)
def get_course(course_id):
    return success({"course": _tree(course_id)})


@manage_bp.patch("/courses/<int:course_id>")
@roles_required(*STAFF)
def update_course(course_id):
    course = A.update_course(current_user, course_id, _body(CourseSchema(), partial=True))
    return success({"course": _tree(course)}, "Course updated.")


@manage_bp.delete("/courses/<int:course_id>")
@roles_required(*STAFF)
def archive_course(course_id):
    A.archive_course(current_user, course_id)
    return success(None, "Course archived.")


@manage_bp.post("/courses/<int:course_id>/submit")
@roles_required(*STAFF)
def submit_course(course_id):
    course = A.submit_course(current_user, course_id, _body(NoteSchema())["note"])
    return success({"course": _tree(course)}, "Submitted for review.")


@manage_bp.get("/courses/<int:course_id>/approvals")
@roles_required(*STAFF)
def approvals(course_id):
    return success({"approvals": A.approval_history(current_user, course_id)})


@manage_bp.post("/courses/<int:course_id>/review")
@roles_required("admin")
def review_course(course_id):
    data = _body(ReviewSchema())
    course = A.review_course(current_user, course_id, data["decision"], data["note"])
    return success({"course": _tree(course)}, "Course published." if data["decision"] == "approve" else "Course rejected.")


@manage_bp.post("/courses/<int:course_id>/unpublish")
@roles_required("admin")
def unpublish_course(course_id):
    course = A.unpublish_course(current_user, course_id, _body(NoteSchema())["note"])
    return success({"course": _tree(course)}, "Course unpublished.")


# --------------------------------------------------------------------------- modules / lessons / resources / quizzes
@manage_bp.post("/courses/<int:course_id>/modules")
@roles_required(*STAFF)
def add_module(course_id):
    A.add_module(current_user, course_id, _body(ModuleSchema()))
    return success({"course": _tree(course_id)}, "Module added.", 201)


@manage_bp.put("/courses/<int:course_id>/structure")
@roles_required(*STAFF)
def set_structure(course_id):
    A.set_structure(current_user, course_id, _body(StructureSchema())["modules"])
    return success({"course": _tree(course_id)}, "Order saved.")


@manage_bp.patch("/modules/<int:module_id>")
@roles_required(*STAFF)
def update_module(module_id):
    module = A.update_module(current_user, module_id, _body(ModuleSchema(), partial=True))
    return success({"course": _tree(module.course_id)}, "Module updated.")


@manage_bp.delete("/modules/<int:module_id>")
@roles_required(*STAFF)
def delete_module(module_id):
    A.delete_module(current_user, module_id)
    return success(None, "Module deleted.")


@manage_bp.post("/modules/<int:module_id>/lessons")
@roles_required(*STAFF)
def add_lesson(module_id):
    data = _body(LessonSchema())
    data.pop("module_id", None)
    lesson = A.add_lesson(current_user, module_id, data)
    return success({"course": _tree(lesson.module.course_id), "lesson_id": lesson.id}, "Lesson added.", 201)


@manage_bp.patch("/lessons/<int:lesson_id>")
@roles_required(*STAFF)
def update_lesson(lesson_id):
    lesson = A.update_lesson(current_user, lesson_id, _body(LessonSchema(), partial=True))
    return success({"course": _tree(lesson.module.course_id)}, "Lesson updated.")


@manage_bp.delete("/lessons/<int:lesson_id>")
@roles_required(*STAFF)
def delete_lesson(lesson_id):
    A.delete_lesson(current_user, lesson_id)
    return success(None, "Lesson deleted.")


@manage_bp.post("/lessons/<int:lesson_id>/resources")
@roles_required(*STAFF)
def add_resource(lesson_id):
    resource = A.add_resource(current_user, lesson_id, _body(ResourceSchema()))
    return success({"resource": S.resource_dict(resource)}, "Resource added.", 201)


@manage_bp.post("/lessons/<int:lesson_id>/files")
@roles_required(*STAFF)
@limiter.limit("30 per minute")
def upload_file(lesson_id):
    request.max_content_length = file_service.request_limit()  # raised for this route only
    resource = A.upload_resource(current_user, lesson_id, request.form.get("title", ""), request.files.get("file"))
    return success({"resource": S.resource_dict(resource)}, "File uploaded.", 201)


@manage_bp.delete("/resources/<int:resource_id>")
@roles_required(*STAFF)
def delete_resource(resource_id):
    A.delete_resource(current_user, resource_id)
    return success(None, "Resource deleted.")


@manage_bp.put("/lessons/<int:lesson_id>/quiz")
@roles_required(*STAFF)
def set_quiz(lesson_id):
    quiz = A.set_quiz(current_user, lesson_id, _body(QuizSchema()))
    return success({"quiz": S.author_quiz(quiz)}, "Quiz saved.")


@manage_bp.delete("/lessons/<int:lesson_id>/quiz")
@roles_required(*STAFF)
def delete_quiz(lesson_id):
    A.delete_quiz(current_user, lesson_id)
    return success(None, "Quiz deleted.")


# --------------------------------------------------------------------------- admin: categories and paths
@manage_bp.post("/categories")
@roles_required("admin")
def create_category():
    return success({"category": A.create_category(current_user, _body(CategorySchema())["name"])}, "Category created.", 201)


@manage_bp.patch("/categories/<int:category_id>")
@roles_required("admin")
def rename_category(category_id):
    return success({"category": A.rename_category(current_user, category_id, _body(CategorySchema())["name"])}, "Category renamed.")


@manage_bp.delete("/categories/<int:category_id>")
@roles_required("admin")
def delete_category(category_id):
    A.delete_category(current_user, category_id)
    return success(None, "Category deleted.")


@manage_bp.get("/learning-paths")
@roles_required("admin")
def list_paths():
    return success({"learning_paths": A.list_paths_admin()})


@manage_bp.post("/learning-paths")
@roles_required("admin")
def create_path():
    path = A.create_path(current_user, _body(PathSchema()))
    return success({"learning_path": A.path_admin_dict(path)}, "Learning path created.", 201)


@manage_bp.patch("/learning-paths/<int:path_id>")
@roles_required("admin")
def update_path(path_id):
    path = A.update_path(current_user, path_id, _body(PathSchema(), partial=True))
    return success({"learning_path": A.path_admin_dict(path)}, "Learning path updated.")


@manage_bp.delete("/learning-paths/<int:path_id>")
@roles_required("admin")
def archive_path(path_id):
    A.archive_path(current_user, path_id)
    return success(None, "Learning path archived.")


@manage_bp.put("/learning-paths/<int:path_id>/courses")
@roles_required("admin")
def set_path_courses(path_id):
    path = A.set_path_courses(current_user, path_id, _body(PathCoursesSchema())["course_ids"])
    return success({"learning_path": A.path_admin_dict(path)}, "Courses updated.")


@manage_bp.post("/learning-paths/<int:path_id>/status")
@roles_required("admin")
def set_path_status(path_id):
    path = A.set_path_status(current_user, path_id, _body(PathStatusSchema())["publish"])
    return success({"learning_path": A.path_admin_dict(path)}, "Learning path updated.")
