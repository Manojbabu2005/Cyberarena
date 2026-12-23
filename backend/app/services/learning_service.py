"""
FILE: app/services/learning_service.py

PURPOSE:
    Everything a learner does inside a course: enrol, open the course
    outline, read a lesson, mark it complete, resume where they left off,
    and enrol in learning paths.

ACCESS RULES (tested in tests/test_learning.py):
    * Lesson content requires an enrolment in a *published* course.
    * The course's own instructor and admins may preview any lesson of a
      course they manage, even unpublished, without enrolling.
    * Anyone else gets 404 for unpublished content (we do not even confirm
      it exists) and 403 "not_enrolled" for published content.
    * A lesson that has a quiz is only "complete" after the quiz is passed.

USED BY:
    api/learning/routes.py, services/quiz_service.py
"""
from app.errors import ApiError
from app.extensions import db
from app.models import ContentStatus, Course, Enrollment, LessonProgress, PathEnrollment, RoleName
from app.models import NotificationType, User
from app.services import audit_service, notification_service
from app.services import lms_serializers as S
from app.services.catalog_service import get_published_course, path_courses_of, path_detail
from app.services.progress import (
    completed_lesson_ids,
    course_of_lesson,
    course_progress_map,
    progress_dict,
    refresh_course_completion,
)
from app.models import LearningPath
from app.utils.time import utcnow


def is_course_staff(user, course: Course) -> bool:
    return user.has_any_role(RoleName.ADMIN.value) or (
        course.instructor_id == user.id and user.has_any_role(RoleName.INSTRUCTOR.value)
    )


def lock_learner(user_id: int) -> None:
    """Handle one learning change per user at a time (until commit or rollback).

    Enrolling, completing a lesson and submitting a quiz all check first and
    insert afterwards. Without the lock, a double click could pass the check
    twice: a duplicate-key error, or more quiz attempts than allowed.
    Other users are not affected. SQLite ignores row locks; PostgreSQL is the
    supported database (tests/test_concurrency.py).
    """
    db.session.execute(db.select(User.id).where(User.id == user_id).with_for_update(key_share=True))


def get_enrollment(user_id: int, course_id: int) -> Enrollment | None:
    return db.session.execute(
        db.select(Enrollment).filter_by(user_id=user_id, course_id=course_id)
    ).unique().scalar_one_or_none()


def _require_course_access(user, course: Course | None) -> Enrollment | None:
    """Return the enrolment (None for staff previews) or raise."""
    if course is None or course.deleted_at is not None:
        raise ApiError(404, "not_found", "Not found.")
    staff = is_course_staff(user, course)
    if course.status != ContentStatus.PUBLISHED.value and not staff:
        raise ApiError(404, "not_found", "Not found.")
    enrollment = get_enrollment(user.id, course.id)
    if enrollment is None and not staff:
        raise ApiError(403, "not_enrolled", "Enrol in this course to access its lessons.")
    return enrollment


# --------------------------------------------------------------------------- enrolment
def enroll(user, slug: str) -> dict:
    lock_learner(user.id)
    course = get_published_course(slug)
    enrollment = get_enrollment(user.id, course.id)
    created = enrollment is None
    if created:
        enrollment = Enrollment(user_id=user.id, course_id=course.id, last_activity_at=utcnow())
        db.session.add(enrollment)
        audit_service.record("learning.enrolled", actor_id=user.id, target_type="course", target_id=course.id)
        notification_service.notify(
            user.id, NotificationType.ENROLLMENT, f"Enrolled in {course.title}",
            "Your progress is saved automatically. Good luck!", f"/app/student/learn/{course.slug}",
        )
        db.session.commit()
    progress = progress_dict(course, enrollment, completed_lesson_ids(user.id, [l.id for l in S.course_lessons(course)]))
    return {"created": created, "enrollment": progress}


def my_enrollments(user) -> list[dict]:
    rows = db.session.execute(
        db.select(Enrollment)
        .join(Course, Course.id == Enrollment.course_id)
        .where(Enrollment.user_id == user.id, Course.deleted_at.is_(None), Course.status == ContentStatus.PUBLISHED.value)
        .order_by(Enrollment.last_activity_at.desc().nulls_last(), Enrollment.enrolled_at.desc())
    ).unique().scalars().all()
    courses = [e.course for e in rows]
    progress = course_progress_map(user, courses)
    return [{**S.course_card(c), "enrollment": progress[c.id]} for c in courses]


def enroll_path(user, slug: str) -> dict:
    lock_learner(user.id)
    detail = path_detail(slug)  # raises 404 if not published
    path = db.session.get(LearningPath, detail["id"])
    if db.session.execute(db.select(PathEnrollment).filter_by(user_id=user.id, path_id=path.id)).scalar_one_or_none() is None:
        db.session.add(PathEnrollment(user_id=user.id, path_id=path.id))
        notification_service.notify(
            user.id, NotificationType.ENROLLMENT, f"Enrolled in the {path.title} learning path",
            "You are now enrolled in every course of this path.", f"/app/student/learning-paths/{path.slug}",
        )
    for course in path_courses_of(path):
        if get_enrollment(user.id, course.id) is None:
            db.session.add(Enrollment(user_id=user.id, course_id=course.id))
    audit_service.record("learning.path_enrolled", actor_id=user.id, target_type="learning_path", target_id=path.id)
    db.session.commit()
    return path_detail(slug, user)


def my_paths(user) -> list[dict]:
    rows = db.session.execute(
        db.select(PathEnrollment).where(PathEnrollment.user_id == user.id).order_by(PathEnrollment.enrolled_at.desc())
    ).unique().scalars().all()
    result = []
    for row in rows:
        path = row.path
        if path.deleted_at is not None or path.status != ContentStatus.PUBLISHED.value:
            continue
        result.append(path_detail(path.slug, user))
    return result


# --------------------------------------------------------------------------- course outline and lessons
def course_outline(user, slug: str) -> dict:
    course = db.session.execute(db.select(Course).filter_by(slug=slug)).unique().scalar_one_or_none()
    enrollment = _require_course_access(user, course)
    lesson_ids = [l.id for l in S.course_lessons(course)]
    completed = completed_lesson_ids(user.id, lesson_ids)
    data = S.course_card(course)
    data["syllabus"] = S.course_syllabus(course, completed)
    data["enrollment"] = progress_dict(course, enrollment, completed) if enrollment else None
    data["preview"] = enrollment is None
    return data


def _neighbours(course, lesson_id):
    ordered = S.course_lessons(course)
    index = next(i for i, l in enumerate(ordered) if l.id == lesson_id)
    prev_l = ordered[index - 1] if index > 0 else None
    next_l = ordered[index + 1] if index + 1 < len(ordered) else None
    as_ref = lambda l: {"id": l.id, "title": l.title} if l else None  # noqa: E731
    return as_ref(prev_l), as_ref(next_l), index + 1, len(ordered)


def get_lesson(user, lesson_id: int) -> dict:
    lesson, course = course_of_lesson(lesson_id)
    enrollment = _require_course_access(user, course)
    if enrollment is not None:
        enrollment.last_lesson_id = lesson.id
        enrollment.last_activity_at = utcnow()
        db.session.commit()
    previous, nxt, number, total = _neighbours(course, lesson.id)
    completed = completed_lesson_ids(user.id, [lesson.id])
    data = S.lesson_body(lesson)
    data.update(
        {
            "course": {"id": course.id, "slug": course.slug, "title": course.title},
            "module": {"id": lesson.module.id, "title": lesson.module.title},
            "position": {"number": number, "total": total},
            "previous": previous,
            "next": nxt,
            "completed": lesson.id in completed,
            "quiz": {"id": lesson.quiz.id, "title": lesson.quiz.title, "question_count": len(lesson.quiz.questions)}
            if lesson.quiz
            else None,
            "preview": enrollment is None,
        }
    )
    return data


def record_lesson_completion(user_id: int, lesson, course, enrollment) -> None:
    """Idempotently mark a lesson complete and update course completion. Caller commits."""
    exists = db.session.execute(
        db.select(LessonProgress.id).filter_by(user_id=user_id, lesson_id=lesson.id)
    ).scalar_one_or_none()
    if exists is None:
        db.session.add(LessonProgress(user_id=user_id, lesson_id=lesson.id))
        db.session.flush()
        notification_service.notify(
            user_id, NotificationType.LESSON_COMPLETED, f"Lesson completed: {lesson.title}",
            course.title, f"/app/student/learn/{course.slug}/lessons/{lesson.id}",
        )
    enrollment.last_activity_at = utcnow()
    was_complete = enrollment.completed_at is not None
    refresh_course_completion(user_id, course, enrollment)
    if enrollment.completed_at is not None and not was_complete:
        audit_service.record("learning.course_completed", actor_id=user_id, target_type="course", target_id=course.id)
        notification_service.notify(
            user_id, NotificationType.COURSE_COMPLETED, f"Course completed: {course.title}",
            "Congratulations on finishing every lesson!", f"/app/student/courses/{course.slug}",
        )


def complete_lesson(user, lesson_id: int) -> dict:
    lock_learner(user.id)
    lesson, course = course_of_lesson(lesson_id)
    enrollment = _require_course_access(user, course)
    if enrollment is None:
        raise ApiError(400, "preview_only", "Previews do not track progress. Enrol to save progress.")
    if lesson.quiz is not None and lesson.quiz.questions:
        from app.services.quiz_service import has_passed

        if not has_passed(user.id, lesson.quiz.id):
            raise ApiError(409, "quiz_required", "Pass this lesson's quiz to complete it.")
    record_lesson_completion(user.id, lesson, course, enrollment)
    db.session.commit()
    completed = completed_lesson_ids(user.id, [l.id for l in S.course_lessons(course)])
    return progress_dict(course, enrollment, completed)


def resume(user) -> dict | None:
    """Most recently active published course and the lesson to continue with."""
    enrollments = my_enrollments(user)
    for item in enrollments:
        if not item["enrollment"]["completed"]:
            return {"course_slug": item["slug"], "course_title": item["title"], "lesson_id": item["enrollment"]["resume_lesson_id"]}
    if enrollments:
        first = enrollments[0]
        return {"course_slug": first["slug"], "course_title": first["title"], "lesson_id": first["enrollment"]["resume_lesson_id"]}
    return None
