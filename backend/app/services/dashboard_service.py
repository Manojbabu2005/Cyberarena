"""
FILE: app/services/dashboard_service.py

PURPOSE:
    Builds the student dashboard (spec page 11, Phase 4) and the learning
    statistics shown on the profile, entirely from real tables:

      enrollments + lesson_progress  -> course progress, completed / pending lessons
      lesson_progress + quiz_attempts -> learning activity, streaks, recent activity
      quiz_attempts                  -> quiz performance
      courses, categories, paths     -> recommended content
      notifications                  -> recent notifications
      challenge_submissions + points_transactions -> CTF card, recent
                                        challenges, points and rank (Phase 5)

      lab_sessions                   -> labs card and recent labs (Phase 6)

      points_transactions, user_achievements, announcements -> level, badges, news (Phase 8)

KEY CONCEPTS:
    * "Activity" = completing a lesson or submitting a quiz attempt.
    * Days are counted in the learner's local time: the browser sends its
      UTC offset (`utc_offset_minutes`, e.g. 330 for India) because a lesson
      at 00:30 IST is still "yesterday" in UTC.
    * Current streak: consecutive active days ending today, or ending
      yesterday (so the streak is not "lost" before the learner has had a
      chance to study today).
"""
from collections import Counter
from datetime import date, timedelta

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from app.extensions import db
from app.models import (
    Challenge,
    ChallengeSubmission,
    ContentStatus,
    Course,
    Enrollment,
    Lab,
    LabSession,
    LabSessionStatus,
    Lesson,
    LessonProgress,
    Module,
    Quiz,
    QuizAttempt,
    path_courses,
)
from app.services import lms_serializers as S
from app.services import achievement_service, announcement_service, ctf_service, lab_service, notification_service
from app.services.progress import streaks
from app.services.learning_service import my_enrollments, resume
from app.utils.time import as_utc, iso, utcnow

ACTIVITY_DAYS = 14


def _local_date(ts, offset: timedelta) -> date:
    return (as_utc(ts) + offset).date()


def _completions(user_id: int):
    return db.session.execute(
        db.select(LessonProgress.completed_at, Lesson.id, Lesson.title, Lesson.estimated_minutes, Course.slug, Course.title)
        .join(Lesson, Lesson.id == LessonProgress.lesson_id)
        .join(Module, Module.id == Lesson.module_id)
        .join(Course, Course.id == Module.course_id)
        .where(LessonProgress.user_id == user_id, Course.deleted_at.is_(None))
        .order_by(LessonProgress.completed_at.desc())
    ).all()


def _attempts(user_id: int):
    return db.session.execute(
        db.select(QuizAttempt.submitted_at, QuizAttempt.percentage, QuizAttempt.passed, Quiz.id, Quiz.title,
                  Lesson.id, Course.slug, Course.title)
        .join(Quiz, Quiz.id == QuizAttempt.quiz_id)
        .join(Lesson, Lesson.id == Quiz.lesson_id)
        .join(Module, Module.id == Lesson.module_id)
        .join(Course, Course.id == Module.course_id)
        .where(QuizAttempt.user_id == user_id, Course.deleted_at.is_(None))
        .order_by(QuizAttempt.submitted_at.desc())
    ).all()


def quiz_performance(attempts) -> dict:
    best: dict[int, float] = {}
    passed_quizzes = set()
    for _at, pct, passed, quiz_id, *_rest in attempts:
        best[quiz_id] = max(best.get(quiz_id, 0.0), pct)
        if passed:
            passed_quizzes.add(quiz_id)
    return {
        "attempts": len(attempts),
        "quizzes_attempted": len(best),
        "quizzes_passed": len(passed_quizzes),
        "average_best_score": round(sum(best.values()) / len(best), 1) if best else None,
    }


def learning_stats(user, courses: list[dict] | None = None, completions=None, attempts=None) -> dict:
    """Totals shared by the dashboard and the profile page."""
    courses = my_enrollments(user) if courses is None else courses
    completions = _completions(user.id) if completions is None else completions
    attempts = _attempts(user.id) if attempts is None else attempts
    total_lessons = sum(c["enrollment"]["total_lessons"] for c in courses)
    done_in_enrolled = sum(c["enrollment"]["completed_lessons"] for c in courses)
    completed = [c for c in courses if c["enrollment"]["completed"]]
    return {
        "enrolled_courses": len(courses),
        "active_courses": len(courses) - len(completed),
        "completed_courses": len(completed),
        "completed_lessons": len(completions),
        "pending_lessons": max(0, total_lessons - done_in_enrolled),
        "overall_progress_percent": round(100 * done_in_enrolled / total_lessons) if total_lessons else 0,
        "learning_minutes": sum(row[3] or 0 for row in completions),
        "quiz": quiz_performance(attempts),
    }


def _activity(completions, attempts, offset: timedelta, today: date) -> tuple[list[dict], set[date]]:
    lessons_by_day = Counter(_local_date(r[0], offset) for r in completions)
    quizzes_by_day = Counter(_local_date(r[0], offset) for r in attempts)
    days = []
    for i in range(ACTIVITY_DAYS - 1, -1, -1):
        d = today - timedelta(days=i)
        days.append({"date": d.isoformat(), "lessons": lessons_by_day.get(d, 0), "quizzes": quizzes_by_day.get(d, 0)})
    return days, set(lessons_by_day) | set(quizzes_by_day)


def _recent_activity(user_id: int, completions, attempts, limit: int = 8) -> list[dict]:
    events = []
    for at, lesson_id, title, _mins, slug, course_title in completions[:limit]:
        events.append({"type": "lesson_completed", "title": f"Completed “{title}”", "course": course_title,
                       "link": f"/app/student/learn/{slug}/lessons/{lesson_id}", "at": at})
    for at, pct, passed, _qid, quiz_title, lesson_id, slug, course_title in attempts[:limit]:
        events.append({"type": "quiz_passed" if passed else "quiz_attempted",
                       "title": f"{'Passed' if passed else 'Attempted'} “{quiz_title}” — {pct:g}%",
                       "course": course_title, "link": f"/app/student/learn/{slug}/lessons/{lesson_id}", "at": at})
    rows = db.session.execute(
        db.select(Enrollment.enrolled_at, Enrollment.completed_at, Course.slug, Course.title)
        .join(Course, Course.id == Enrollment.course_id)
        .where(Enrollment.user_id == user_id, Course.deleted_at.is_(None))
        .order_by(Enrollment.enrolled_at.desc()).limit(limit)
    ).all()
    for enrolled_at, completed_at, slug, title in rows:
        events.append({"type": "enrolled", "title": f"Enrolled in {title}", "course": title,
                       "link": f"/app/student/courses/{slug}", "at": enrolled_at})
        if completed_at:
            events.append({"type": "course_completed", "title": f"Completed the course {title}", "course": title,
                           "link": f"/app/student/courses/{slug}", "at": completed_at})
    for sub, challenge in _recent_solves(user_id, limit):
        events.append({"type": "challenge_solved", "title": f"Solved the challenge “{challenge.title}”",
                       "course": f"CTF · +{sub.points_awarded} points" if sub.points_awarded else "CTF",
                       "link": f"/app/student/ctf/{challenge.slug}", "at": sub.created_at})
    for s in db.session.execute(
        db.select(LabSession).options(joinedload(LabSession.lab).lazyload(Lab.tasks))
        .where(LabSession.user_id == user_id, LabSession.status == LabSessionStatus.COMPLETED)
        .order_by(LabSession.ended_at.desc()).limit(limit)
    ).scalars():
        events.append({"type": "lab_completed", "title": f"Completed the lab “{s.lab.title}”", "course": "Virtual lab",
                       "link": f"/app/labs/{s.lab.slug}/results", "at": s.ended_at})
    events.sort(key=lambda e: as_utc(e["at"]), reverse=True)
    return [{**e, "at": iso(e["at"])} for e in events[:limit]]


def _recent_solves(user_id: int, limit: int):
    """First correct submission per challenge (later re-submissions are not news)."""
    first = (
        db.select(func.min(ChallengeSubmission.id))
        .where(ChallengeSubmission.user_id == user_id, ChallengeSubmission.is_correct.is_(True))
        .group_by(ChallengeSubmission.challenge_id)
    )
    return db.session.execute(
        db.select(ChallengeSubmission, Challenge)
        .join(Challenge, Challenge.id == ChallengeSubmission.challenge_id)
        .where(ChallengeSubmission.id.in_(first))
        .order_by(ChallengeSubmission.created_at.desc()).limit(limit)
    ).all()


def ctf_card(user) -> dict:
    """Points, rank and recent solves for the dashboard (from the ledger)."""
    summary = ctf_service.summary(user)
    return {
        **summary,
        "recent": [
            {"slug": c.slug, "title": c.title, "points_awarded": s.points_awarded, "at": iso(s.created_at)}
            for s, c in _recent_solves(user.id, 3)
        ],
    }


def recommendations(user, enrolled_ids: set[int], limit: int = 3) -> list[dict]:
    published = db.select(Course).where(Course.status == ContentStatus.PUBLISHED.value, Course.deleted_at.is_(None))
    if enrolled_ids:
        published = published.where(Course.id.not_in(enrolled_ids))
    picked: dict[int, tuple[Course, str]] = {}

    def add(courses, reason):
        for course in courses:
            if len(picked) >= limit:
                return
            picked.setdefault(course.id, (course, reason))

    if enrolled_ids:
        # 1. Other courses in learning paths that contain a course you take.
        path_ids = db.select(path_courses.c.path_id).where(path_courses.c.course_id.in_(enrolled_ids))
        same_path = db.session.execute(
            published.join(path_courses, path_courses.c.course_id == Course.id)
            .where(path_courses.c.path_id.in_(path_ids)).order_by(path_courses.c.position).limit(limit * 3)
        ).unique().scalars().all()
        add(same_path, "Next in a learning path you follow")
        # 2. Same categories as your courses.
        category_ids = db.select(Course.category_id).where(Course.id.in_(enrolled_ids), Course.category_id.is_not(None))
        same_category = db.session.execute(
            published.where(Course.category_id.in_(category_ids)).order_by(Course.published_at.desc()).limit(limit * 3)
        ).unique().scalars().all()
        for course in same_category:
            add([course], f"More {course.category.name}" if course.category else "Related to your courses")
    # 3. Beginner-friendly, then newest.
    rest = db.session.execute(
        published.order_by((Course.difficulty == "beginner").desc(), Course.published_at.desc()).limit(limit * 3)
    ).unique().scalars().all()
    for course in rest:
        add([course], "A good place to start" if course.difficulty == "beginner" else "New in the catalogue")
    return [{**S.course_card(c), "reason": reason} for c, reason in picked.values()]


def remember_offset(user, minutes: int) -> None:
    """Streak badges are also checked when no browser is involved, so keep the learner's last known offset."""
    if user.profile is not None and user.profile.utc_offset_minutes != minutes:
        user.profile.utc_offset_minutes = minutes
        db.session.commit()


def dashboard(user, utc_offset_minutes: int | None = None) -> dict:
    if utc_offset_minutes is None:
        utc_offset_minutes = user.profile.utc_offset_minutes if user.profile else 0
    else:
        remember_offset(user, utc_offset_minutes)
    offset = timedelta(minutes=utc_offset_minutes)
    today = (utcnow() + offset).date()
    courses = my_enrollments(user)
    completions = _completions(user.id)
    attempts = _attempts(user.id)
    activity, active_days = _activity(completions, attempts, offset, today)
    in_progress = [c for c in courses if not c["enrollment"]["completed"]]
    return {
        "stats": learning_stats(user, courses, completions, attempts),
        "streak": streaks(active_days, today),
        "activity": activity,
        "recent_activity": _recent_activity(user.id, completions, attempts),
        "courses": (in_progress or courses)[:4],
        "resume": resume(user, courses),
        "recommendations": recommendations(user, {c["id"] for c in courses}),
        "notifications": {"recent": notification_service.recent(user), "unread_count": notification_service.unread_count(user)},
        "ctf": ctf_card(user),
        "labs": lab_service.dashboard_card(user),
        "achievements": achievement_service.dashboard_card(user),
        "announcements": announcement_service.visible(user, 3),
    }
