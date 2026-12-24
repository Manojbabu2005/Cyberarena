"""
FILE: app/services/authoring_service.py

PURPOSE:
    Content creation and the publication workflow for courses (instructors
    and admins) and learning paths / categories (admins).

PERMISSION MODEL (spec 2.2 / 2.3, tested in tests/test_authoring.py):
    * An instructor manages only courses where ``course.instructor_id`` is them.
    * An instructor may edit a course only while it is ``draft`` or ``rejected``.
      Published or pending courses are locked for instructors; admins may edit
      anything (e.g. to fix a typo in a live course).
    * Workflow:  draft --submit--> pending_review --approve--> published
                                                 \\--reject--> rejected --submit--> ...
      published --unpublish (admin)--> draft
      Admins can also approve a draft directly (publishing their own content).
    * Every transition is recorded in content_approvals and audit_logs.
    * "Delete" archives (soft delete) so enrolments and history survive.

QUIZZES:
    ``set_quiz`` replaces the whole quiz in one request and validates it:
    single / true_false need exactly one correct option, multiple needs at
    least one, every question needs 2+ options. Replacing a quiz on a course
    that already has attempts is blocked to protect learners' results.

SIMULTANEOUS REQUESTS:
    Every change locks the course row first, so an edit cannot slip in while
    the course is being submitted or approved, and a double click cannot
    create two quizzes for one lesson.
"""
from app.errors import ApiError
from app.extensions import db
from app.models import (
    Category,
    ContentApproval,
    ContentStatus,
    Course,
    LearningPath,
    Lesson,
    LessonResource,
    Module,
    NotificationType,
    Question,
    Quiz,
    QuizAttempt,
    QuizOption,
    Role,
    RoleName,
    User,
    path_courses,
)
from app.services import audit_service, file_service, notification_service
from app.services import lms_serializers as S
from app.services.catalog_service import path_courses_of
from app.utils.content import slugify
from app.utils.time import iso, utcnow

EDITABLE_BY_INSTRUCTOR = {ContentStatus.DRAFT.value, ContentStatus.REJECTED.value}


def _is_admin(user) -> bool:
    return user.has_any_role(RoleName.ADMIN.value)


def _unique_slug(model, title: str, exclude_id=None) -> str:
    base = slugify(title)
    slug, n = base, 2
    while True:
        query = db.select(model.id).filter_by(slug=slug)
        if exclude_id is not None:
            query = query.where(model.id != exclude_id)
        if db.session.execute(query).first() is None:
            return slug
        slug, n = f"{base}-{n}", n + 1


# --------------------------------------------------------------------------- course access helpers
def _get_course(course_id: int, lock: bool = False) -> Course:
    if lock:
        db.session.execute(db.select(Course.id).where(Course.id == course_id).with_for_update(key_share=True))
        course = db.session.get(Course, course_id, populate_existing=True)
    else:
        course = db.session.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise ApiError(404, "not_found", "Course not found.")
    return course


def get_managed_course(user, course_id: int, lock: bool = False) -> Course:
    course = _get_course(course_id, lock)
    if not _is_admin(user) and course.instructor_id != user.id:
        # 404, not 403: instructors cannot probe other instructors' drafts.
        raise ApiError(404, "not_found", "Course not found.")
    return course


def get_editable_course(user, course_id: int) -> Course:
    course = get_managed_course(user, course_id, lock=True)
    if not _is_admin(user) and course.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "This course is submitted or published and can no longer be edited by instructors.")
    return course


def _course_of_module(module_id: int):
    module = db.session.get(Module, module_id)
    if module is None:
        raise ApiError(404, "not_found", "Module not found.")
    return module


def _lesson(lesson_id: int) -> Lesson:
    lesson = db.session.get(Lesson, lesson_id)
    if lesson is None:
        raise ApiError(404, "not_found", "Lesson not found.")
    return lesson


def _touch(course: Course) -> None:
    course.updated_at = utcnow()


def _validate_instructor(instructor_id: int) -> None:
    user = db.session.get(User, instructor_id)
    if user is None or not user.has_any_role(RoleName.INSTRUCTOR.value, RoleName.ADMIN.value):
        raise ApiError(422, "validation_error", "Validation failed.", {"instructor_id": ["User is not an instructor."]})


def _validate_category(category_id) -> None:
    if category_id is not None and db.session.get(Category, category_id) is None:
        raise ApiError(422, "validation_error", "Validation failed.", {"category_id": ["Unknown category."]})


# --------------------------------------------------------------------------- courses
def list_managed_courses(user, status=None) -> list[dict]:
    query = db.select(Course).where(Course.deleted_at.is_(None))
    if not _is_admin(user):
        query = query.where(Course.instructor_id == user.id)
    if status:
        query = query.where(Course.status == status)
    rows = db.session.execute(query.order_by(Course.updated_at.desc())).unique().scalars()
    return [S.course_card(c) for c in rows]


def create_course(user, data: dict) -> Course:
    instructor_id = data.pop("instructor_id", None)
    if instructor_id is not None and not _is_admin(user):
        raise ApiError(403, "forbidden", "Only administrators can assign a course to another instructor.")
    instructor_id = instructor_id or user.id
    _validate_instructor(instructor_id)
    _validate_category(data.get("category_id"))
    course = Course(**data, instructor_id=instructor_id, slug=_unique_slug(Course, data["title"]))
    db.session.add(course)
    db.session.flush()
    audit_service.record("content.course_created", actor_id=user.id, target_type="course", target_id=course.id)
    db.session.commit()
    return course


def update_course(user, course_id: int, data: dict) -> Course:
    course = get_editable_course(user, course_id)
    if "instructor_id" in data:
        if not _is_admin(user):
            raise ApiError(403, "forbidden", "Only administrators can reassign a course.")
        _validate_instructor(data["instructor_id"])
    if "category_id" in data:
        _validate_category(data["category_id"])
    for key, value in data.items():
        setattr(course, key, value)
    if "title" in data and course.status != ContentStatus.PUBLISHED.value:
        course.slug = _unique_slug(Course, course.title, exclude_id=course.id)
    audit_service.record("content.course_updated", actor_id=user.id, target_type="course", target_id=course.id,
                         details={"fields": sorted(data)})
    db.session.commit()
    return course


def archive_course(user, course_id: int) -> None:
    course = get_managed_course(user, course_id, lock=True)
    if not _is_admin(user) and course.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "content_locked", "Ask an administrator to archive a submitted or published course.")
    course.status = ContentStatus.ARCHIVED.value
    course.deleted_at = utcnow()
    audit_service.record("content.course_archived", actor_id=user.id, target_type="course", target_id=course.id)
    db.session.commit()


def _approval(course_type, content_id, action, actor, note=""):
    db.session.add(ContentApproval(content_type=course_type, content_id=content_id, action=action, actor_id=actor.id, note=note))
    audit_service.record(f"content.{course_type}_{action}", actor_id=actor.id, target_type=course_type, target_id=content_id)


def submit_course(user, course_id: int, note: str = "") -> Course:
    course = get_managed_course(user, course_id, lock=True)
    if course.status not in EDITABLE_BY_INSTRUCTOR:
        raise ApiError(409, "invalid_status", f"A {course.status} course cannot be submitted.")
    if not S.course_lessons(course):
        raise ApiError(409, "course_incomplete", "Add at least one lesson before submitting for review.")
    course.status = ContentStatus.PENDING_REVIEW.value
    _approval("course", course.id, "submitted", user, note)
    notification_service.notify_admins(
        NotificationType.CONTENT_REVIEW, f"Course submitted for review: {course.title}",
        f"Submitted by {user.full_name}." + (f" Note: {note}" if note else ""),
        f"/app/admin/courses?edit={course.id}", exclude_id=user.id,
    )
    db.session.commit()
    return course


def review_course(admin, course_id: int, decision: str, note: str = "") -> Course:
    course = _get_course(course_id, lock=True)
    if course.status not in {ContentStatus.PENDING_REVIEW.value, ContentStatus.DRAFT.value, ContentStatus.REJECTED.value}:
        raise ApiError(409, "invalid_status", f"A {course.status} course cannot be reviewed.")
    if decision == "approve":
        if not S.course_lessons(course):
            raise ApiError(409, "course_incomplete", "A course needs at least one lesson to be published.")
        course.status = ContentStatus.PUBLISHED.value
        course.published_at = course.published_at or utcnow()
        _approval("course", course.id, "approved", admin, note)
    else:
        if not note.strip():
            raise ApiError(422, "validation_error", "Validation failed.", {"note": ["Explain why the course was rejected."]})
        course.status = ContentStatus.REJECTED.value
        _approval("course", course.id, "rejected", admin, note)
    if course.instructor_id and course.instructor_id != admin.id:
        approved = decision == "approve"
        notification_service.notify(
            course.instructor_id, NotificationType.CONTENT_REVIEW,
            f"Course {'approved and published' if approved else 'needs changes'}: {course.title}",
            note or None, f"/app/instructor/courses?edit={course.id}",
        )
    db.session.commit()
    return course


def unpublish_course(admin, course_id: int, note: str = "") -> Course:
    course = _get_course(course_id, lock=True)
    if course.status != ContentStatus.PUBLISHED.value:
        raise ApiError(409, "invalid_status", "Only published courses can be unpublished.")
    course.status = ContentStatus.DRAFT.value
    _approval("course", course.id, "unpublished", admin, note)
    if course.instructor_id and course.instructor_id != admin.id:
        notification_service.notify(
            course.instructor_id, NotificationType.CONTENT_REVIEW, f"Course unpublished: {course.title}", note or None,
            f"/app/instructor/courses?edit={course.id}",
        )
    db.session.commit()
    return course


def approval_history(user, course_id: int) -> list[dict]:
    get_managed_course(user, course_id)
    rows = db.session.execute(
        db.select(ContentApproval, User.full_name).outerjoin(User, User.id == ContentApproval.actor_id)
        .where(ContentApproval.content_type == "course", ContentApproval.content_id == course_id)
        .order_by(ContentApproval.created_at.desc(), ContentApproval.id.desc())
    ).all()
    return [{"action": r.action, "actor_id": r.actor_id, "actor": name, "note": r.note, "created_at": iso(r.created_at)} for r, name in rows]


def course_options(user) -> dict:
    """Choices for the course form. Only admins may assign another instructor."""
    categories = db.session.execute(db.select(Category).order_by(Category.name)).scalars()
    staff = db.select(User).where(User.is_active.is_(True), User.deleted_at.is_(None),
                                  User.roles.any(Role.name.in_([RoleName.INSTRUCTOR.value, RoleName.ADMIN.value]))).order_by(User.full_name)
    return {"categories": [S.category_dict(c) for c in categories],
            "instructors": [S.instructor_dict(u) for u in db.session.execute(staff).scalars()] if _is_admin(user) else []}


# --------------------------------------------------------------------------- modules / lessons / resources
def _next_position(items) -> int:
    return max((i.position for i in items), default=-1) + 1


def add_module(user, course_id: int, data: dict) -> Module:
    course = get_editable_course(user, course_id)
    position = data.pop("position", None)
    module = Module(course_id=course.id, position=_next_position(course.modules) if position is None else position, **data)
    db.session.add(module)
    _touch(course)
    db.session.commit()
    return module


def update_module(user, module_id: int, data: dict) -> Module:
    module = _course_of_module(module_id)
    get_editable_course(user, module.course_id)
    for key, value in data.items():
        setattr(module, key, value)
    db.session.commit()
    return module


def _has_attempts_or_progress(lesson_ids) -> bool:
    if not lesson_ids:
        return False
    from app.models import LessonProgress

    return db.session.execute(db.select(LessonProgress.id).where(LessonProgress.lesson_id.in_(lesson_ids)).limit(1)).first() is not None


def delete_module(user, module_id: int) -> None:
    module = _course_of_module(module_id)
    get_editable_course(user, module.course_id)
    if _has_attempts_or_progress([l.id for l in module.lessons]):
        raise ApiError(409, "has_learner_progress", "Learners have progress in this module; it cannot be deleted.")
    files = [r.url for l in module.lessons for r in l.resources]
    db.session.delete(module)
    db.session.commit()
    file_service.delete_files(files)


def add_lesson(user, module_id: int, data: dict) -> Lesson:
    module = _course_of_module(module_id)
    get_editable_course(user, module.course_id)
    position = data.pop("position", None)
    lesson = Lesson(module_id=module.id, position=_next_position(module.lessons) if position is None else position, **data)
    db.session.add(lesson)
    db.session.commit()
    return lesson


def update_lesson(user, lesson_id: int, data: dict) -> Lesson:
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    if "module_id" in data:
        target = _course_of_module(data["module_id"])
        if target.course_id != lesson.module.course_id:
            raise ApiError(422, "validation_error", "Validation failed.", {"module_id": ["Module belongs to another course."]})
    for key, value in data.items():
        setattr(lesson, key, value)
    db.session.commit()
    return lesson


def delete_lesson(user, lesson_id: int) -> None:
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    if _has_attempts_or_progress([lesson.id]):
        raise ApiError(409, "has_learner_progress", "Learners have progress in this lesson; it cannot be deleted.")
    files = [r.url for r in lesson.resources]
    db.session.delete(lesson)
    db.session.commit()
    file_service.delete_files(files)


def set_structure(user, course_id: int, modules: list[dict]) -> Course:
    """New order of all modules and lessons in one step; lessons may change module.

    The request must name every existing module and lesson exactly once, so an
    outdated page cannot silently drop something another tab just added.
    """
    course = get_editable_course(user, course_id)
    existing = {m.id: m for m in course.modules}
    lessons = {l.id: l for l in S.course_lessons(course)}
    module_ids = [m["id"] for m in modules]
    lesson_ids = [lid for m in modules for lid in m["lesson_ids"]]
    if sorted(module_ids) != sorted(existing) or sorted(lesson_ids) != sorted(lessons):
        raise ApiError(409, "structure_changed", "This course was changed in the meantime. Reload the page and try again.")
    for m_index, entry in enumerate(modules):
        existing[entry["id"]].position = m_index
        for l_index, lid in enumerate(entry["lesson_ids"]):
            lessons[lid].position = l_index
            lessons[lid].module = existing[entry["id"]]
    _touch(course)
    db.session.commit()
    db.session.expire_all()
    return course


def add_resource(user, lesson_id: int, data: dict) -> LessonResource:
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    resource = LessonResource(lesson_id=lesson.id, position=_next_position(lesson.resources), **data)
    db.session.add(resource)
    db.session.commit()
    return resource


def upload_resource(user, lesson_id: int, title: str, upload) -> LessonResource:
    """Store an uploaded image or document and attach it to the lesson."""
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    url, kind = file_service.save(upload)
    title = (title or "").strip()[:160] or file_service.display_name(upload)
    try:
        resource = LessonResource(lesson_id=lesson.id, position=_next_position(lesson.resources), title=title, url=url,
                                  resource_type="image" if kind == "image" else "download")
        db.session.add(resource)
        db.session.flush()
        audit_service.record("content.file_uploaded", actor_id=user.id, target_type="lesson", target_id=lesson.id, details={"title": title})
        db.session.commit()
    except Exception:
        file_service.delete_files([url])
        raise
    return resource


def delete_resource(user, resource_id: int) -> None:
    resource = db.session.get(LessonResource, resource_id)
    if resource is None:
        raise ApiError(404, "not_found", "Resource not found.")
    get_editable_course(user, resource.lesson.module.course_id)
    url = resource.url
    db.session.delete(resource)
    db.session.commit()
    file_service.delete_files([url])


# --------------------------------------------------------------------------- quizzes
def _validate_quiz(payload: dict) -> None:
    errors = {}
    for index, question in enumerate(payload["questions"]):
        options = question["options"]
        correct = sum(1 for o in options if o["is_correct"])
        qtype = question["question_type"]
        problem = None
        if len(options) < 2:
            problem = "Add at least two options."
        elif qtype == "true_false" and len(options) != 2:
            problem = "True/false questions need exactly two options."
        elif qtype in {"single", "true_false"} and correct != 1:
            problem = "Mark exactly one option as correct."
        elif qtype == "multiple" and correct < 1:
            problem = "Mark at least one option as correct."
        if problem:
            errors[str(index)] = [problem]
    if errors:
        raise ApiError(422, "validation_error", "Validation failed.", {"questions": errors})


def set_quiz(user, lesson_id: int, payload: dict) -> Quiz:
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    _validate_quiz(payload)
    db.session.refresh(lesson, ["quiz"])  # it may have been read before the lock
    if lesson.quiz is not None:
        has_attempts = db.session.execute(db.select(QuizAttempt.id).filter_by(quiz_id=lesson.quiz.id).limit(1)).first()
        if has_attempts:
            raise ApiError(409, "has_learner_progress", "Learners have already attempted this quiz; it cannot be replaced.")
        db.session.delete(lesson.quiz)
        db.session.flush()
    quiz = Quiz(lesson_id=lesson.id, title=payload["title"], pass_percentage=payload["pass_percentage"],
                max_attempts=payload.get("max_attempts"))
    for q_index, q in enumerate(payload["questions"]):
        question = Question(prompt=q["prompt"], question_type=q["question_type"], explanation=q.get("explanation", ""),
                            points=q.get("points", 1), position=q_index)
        question.options = [QuizOption(text=o["text"], is_correct=o["is_correct"], position=i) for i, o in enumerate(q["options"])]
        quiz.questions.append(question)
    db.session.add(quiz)
    audit_service.record("content.quiz_saved", actor_id=user.id, target_type="lesson", target_id=lesson.id)
    db.session.commit()
    db.session.refresh(lesson)
    return quiz


def delete_quiz(user, lesson_id: int) -> None:
    lesson = _lesson(lesson_id)
    get_editable_course(user, lesson.module.course_id)
    if lesson.quiz is None:
        raise ApiError(404, "not_found", "This lesson has no quiz.")
    if db.session.execute(db.select(QuizAttempt.id).filter_by(quiz_id=lesson.quiz.id).limit(1)).first():
        raise ApiError(409, "has_learner_progress", "Learners have already attempted this quiz; it cannot be deleted.")
    db.session.delete(lesson.quiz)
    db.session.commit()


# --------------------------------------------------------------------------- categories and learning paths (admin)
def create_category(admin, name: str) -> dict:
    slug = slugify(name)
    if db.session.execute(db.select(Category.id).filter_by(slug=slug)).first():
        raise ApiError(409, "duplicate", "A category with this name already exists.")
    category = Category(slug=slug, name=name.strip())
    db.session.add(category)
    db.session.commit()
    return S.category_dict(category)


def _get_category(category_id: int) -> Category:
    category = db.session.get(Category, category_id)
    if category is None:
        raise ApiError(404, "not_found", "Category not found.")
    return category


def rename_category(admin, category_id: int, name: str) -> dict:
    """The slug stays, so existing catalogue links keep working."""
    category = _get_category(category_id)
    duplicate = db.select(Category.id).where(db.func.lower(Category.name) == name.strip().lower(), Category.id != category.id)
    if db.session.execute(duplicate).first():
        raise ApiError(409, "duplicate", "A category with this name already exists.")
    category.name = name.strip()
    db.session.commit()
    return S.category_dict(category)


def delete_category(admin, category_id: int) -> None:
    category = _get_category(category_id)
    for model in (Course, LearningPath):
        if db.session.execute(db.select(model.id).where(model.category_id == category.id, model.deleted_at.is_(None)).limit(1)).first():
            raise ApiError(409, "category_in_use", "Courses or learning paths still use this category.")
    db.session.delete(category)
    audit_service.record("content.category_deleted", actor_id=admin.id, target_type="category", target_id=category_id)
    db.session.commit()


def _get_path(path_id: int) -> LearningPath:
    path = db.session.get(LearningPath, path_id)
    if path is None or path.deleted_at is not None:
        raise ApiError(404, "not_found", "Learning path not found.")
    return path


def path_admin_dict(path: LearningPath) -> dict:
    courses = path_courses_of(path, published_only=False)
    data = S.path_card(path, courses)
    data.update({"description": path.description, "category_id": path.category_id,
                 "courses": [{"id": c.id, "title": c.title, "status": c.status} for c in courses]})
    return data


def list_paths_admin() -> list[dict]:
    rows = db.session.execute(db.select(LearningPath).where(LearningPath.deleted_at.is_(None)).order_by(LearningPath.title)).unique().scalars()
    return [path_admin_dict(p) for p in rows]


def create_path(admin, data: dict) -> LearningPath:
    _validate_category(data.get("category_id"))
    path = LearningPath(**data, slug=_unique_slug(LearningPath, data["title"]), created_by_id=admin.id)
    db.session.add(path)
    db.session.flush()
    audit_service.record("content.path_created", actor_id=admin.id, target_type="learning_path", target_id=path.id)
    db.session.commit()
    return path


def update_path(admin, path_id: int, data: dict) -> LearningPath:
    path = _get_path(path_id)
    if "category_id" in data:
        _validate_category(data["category_id"])
    for key, value in data.items():
        setattr(path, key, value)
    db.session.commit()
    return path


def set_path_courses(admin, path_id: int, course_ids: list[int]) -> LearningPath:
    path = _get_path(path_id)
    if len(set(course_ids)) != len(course_ids):
        raise ApiError(422, "validation_error", "Validation failed.", {"course_ids": ["Duplicate course."]})
    for cid in course_ids:
        _get_course(cid)
    db.session.execute(path_courses.delete().where(path_courses.c.path_id == path.id))
    for position, cid in enumerate(course_ids):
        db.session.execute(path_courses.insert().values(path_id=path.id, course_id=cid, position=position))
    db.session.commit()
    return path


def set_path_status(admin, path_id: int, publish: bool) -> LearningPath:
    path = _get_path(path_id)
    if publish:
        if not path_courses_of(path):
            raise ApiError(409, "path_incomplete", "Add at least one published course before publishing the path.")
        path.status = ContentStatus.PUBLISHED.value
        path.published_at = path.published_at or utcnow()
    else:
        path.status = ContentStatus.DRAFT.value
    _approval("learning_path", path.id, "approved" if publish else "unpublished", admin)
    db.session.commit()
    return path


def archive_path(admin, path_id: int) -> None:
    path = _get_path(path_id)
    path.status = ContentStatus.ARCHIVED.value
    path.deleted_at = utcnow()
    audit_service.record("content.path_archived", actor_id=admin.id, target_type="learning_path", target_id=path.id)
    db.session.commit()
