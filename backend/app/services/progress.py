"""
FILE: app/services/progress.py

PURPOSE:
    Calculates learning progress from the database, so every screen
    (catalogue, course page, workspace, later the dashboard) shows the same
    numbers. Progress is *derived* from lesson_progress rows; it is never
    typed in or stored as a separate percentage that could drift.

KEY FUNCTIONS:
    course_progress_map(user, courses) -> {course_id: progress dict} for
        the courses the user is enrolled in (2 queries regardless of count).
    refresh_course_completion(user, course) -> sets/clears
        enrollments.completed_at when all lessons are done.
"""
from datetime import date, timedelta

from app.extensions import db
from app.models import Enrollment, Lesson, LessonProgress, Module, User
from app.utils.time import iso, utcnow


def lock_learner(user_id: int) -> None:
    """Handle one learning change per user at a time (until commit or rollback).

    Enrolling, completing a lesson and submitting a quiz all check first and
    insert afterwards. Without the lock, a double click could pass the check
    twice: a duplicate-key error, or more quiz attempts than allowed.
    Other users are not affected. SQLite ignores row locks; PostgreSQL is the
    supported database (tests/test_concurrency.py).
    """
    db.session.execute(db.select(User.id).where(User.id == user_id).with_for_update(key_share=True))


def streaks(active_days: set[date], today: date) -> dict:
    current = 0
    day = today if today in active_days else today - timedelta(days=1)
    while day in active_days:
        current += 1
        day -= timedelta(days=1)
    longest = run = 0
    previous = None
    for d in sorted(active_days):
        run = run + 1 if previous is not None and d - previous == timedelta(days=1) else 1
        longest = max(longest, run)
        previous = d
    return {"current_days": current, "longest_days": longest, "active_today": today in active_days}


def _lesson_ids(course) -> list[int]:
    return [lesson.id for module in course.modules for lesson in module.lessons]


def completed_lesson_ids(user_id: int, lesson_ids) -> set[int]:
    if not lesson_ids:
        return set()
    return set(
        db.session.execute(
            db.select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user_id, LessonProgress.lesson_id.in_(list(lesson_ids))
            )
        ).scalars()
    )


def resume_lesson_id(course, enrollment, completed: set[int]) -> int | None:
    """Last opened lesson if any, otherwise the first incomplete lesson."""
    ids = _lesson_ids(course)
    if enrollment and enrollment.last_lesson_id in ids:
        return enrollment.last_lesson_id
    for lesson_id in ids:
        if lesson_id not in completed:
            return lesson_id
    return ids[0] if ids else None


def progress_dict(course, enrollment, completed: set[int]) -> dict:
    ids = _lesson_ids(course)
    done = [i for i in ids if i in completed]
    return {
        "enrolled": True,
        "enrolled_at": iso(enrollment.enrolled_at),
        "last_activity_at": iso(enrollment.last_activity_at),
        "completed": enrollment.completed_at is not None,
        "completed_at": iso(enrollment.completed_at),
        "completed_lesson_ids": done,
        "completed_lessons": len(done),
        "total_lessons": len(ids),
        "progress_percent": round(100 * len(done) / len(ids)) if ids else 0,
        "resume_lesson_id": resume_lesson_id(course, enrollment, completed),
    }


def course_progress_map(user, courses) -> dict:
    if user is None or not courses:
        return {}
    by_id = {c.id: c for c in courses}
    enrollments = db.session.execute(
        db.select(Enrollment).where(Enrollment.user_id == user.id, Enrollment.course_id.in_(list(by_id)))
    ).unique().scalars().all()
    all_ids = [lid for e in enrollments for lid in _lesson_ids(by_id[e.course_id])]
    completed = completed_lesson_ids(user.id, all_ids)
    return {e.course_id: progress_dict(by_id[e.course_id], e, completed) for e in enrollments}


def refresh_course_completion(user_id: int, course, enrollment) -> None:
    ids = _lesson_ids(course)
    done = completed_lesson_ids(user_id, ids)
    all_done = bool(ids) and all(i in done for i in ids)
    if all_done and enrollment.completed_at is None:
        enrollment.completed_at = utcnow()
    elif not all_done:
        enrollment.completed_at = None


def course_of_lesson(lesson_id: int):
    lesson = db.session.get(Lesson, lesson_id)
    if lesson is None:
        return None, None
    module = db.session.get(Module, lesson.module_id)
    return lesson, module.course
