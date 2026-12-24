"""
FILE: app/services/analytics_service.py

PURPOSE:
    Numbers for the instructor and admin dashboards, course analytics,
    student progress, and the admin reports (Phase 7, spec part 14).

    Everything is counted from real rows when the page is opened. Nothing is
    estimated: a rate without data is None ("—" on screen), not 0 %.

DEFINITIONS (also in docs/INSTRUCTOR_AND_ADMIN_GUIDE.md):
    active learner    completed a lesson, submitted a quiz or a flag, or
                      started a lab during the period
    average progress  completed lessons / (lessons x enrolments)
    quiz average      mean of each learner's BEST score per quiz
    needs attention   enrolled, not finished, no activity for INACTIVE_DAYS

ACCESS:
    Instructors see only their own content (authoring_service.get_managed_course
    answers 404 for anything else) and learners by name, without e-mail
    addresses. Platform-wide numbers and reports are for admins.

TIME:
    Days are the viewer's local days (utc_offset_minutes), as on the student dashboard.
"""
import csv
import io
from collections import Counter, defaultdict
from datetime import timedelta

from sqlalchemy import func
from sqlalchemy.orm import selectinload

from app.errors import ApiError
from app.extensions import db
from app.models import (
    Achievement,
    AuditLog,
    Challenge,
    ChallengeSubmission,
    ContentApproval,
    ContentStatus,
    Course,
    Enrollment,
    Lab,
    LabSession,
    LabSessionStatus,
    Lesson,
    LessonProgress,
    Module,
    Metric,
    PointsTransaction,
    Quiz,
    QuizAttempt,
    Role,
    RoleName,
    User,
    UserAchievement,
    user_roles,
)
from app.services import audit_service, ctf_authoring_service, lab_authoring_service
from app.services import lms_serializers as S
from app.services.authoring_service import get_managed_course
from app.utils.time import as_utc, iso, utcnow

INACTIVE_DAYS = 14
REPORT_ROWS = 200  # shown on screen; the CSV file has every row
PUBLISHED = ContentStatus.PUBLISHED.value


def percent(part, whole):
    return round(100 * part / whole, 1) if whole else None


def _count(query) -> int:
    return db.session.execute(query).scalar_one() or 0


def _rows(query):
    return db.session.execute(query).all()


# --------------------------------------------------------------------------- periods
def _period(days: int, offset_minutes: int):
    """(offset, first local day, that day's start in UTC) for "the last N days"."""
    offset = timedelta(minutes=offset_minutes)
    local = utcnow() + offset
    midnight = local.replace(hour=0, minute=0, second=0, microsecond=0)
    start = midnight - timedelta(days=days - 1)
    return offset, start.date(), start - offset


def _daily(timestamps, days: int, offset, first) -> list[dict]:
    counts = Counter((as_utc(t) + offset).date() for t in timestamps)
    dates = [first + timedelta(days=i) for i in range(days)]
    return [{"date": d.isoformat(), "count": counts.get(d, 0)} for d in dates]


def _activity_events(since) -> dict[str, list]:
    """(user_id, time) of every learning action since then, by kind."""
    sources = {
        "lessons": (LessonProgress.user_id, LessonProgress.completed_at),
        "quizzes": (QuizAttempt.user_id, QuizAttempt.submitted_at),
        "flags": (ChallengeSubmission.user_id, ChallengeSubmission.created_at),
        "labs": (LabSession.user_id, LabSession.started_at),
    }
    return {kind: _rows(db.select(user, at).where(at >= since)) for kind, (user, at) in sources.items()}


# --------------------------------------------------------------------------- courses
def _course_numbers(course_ids=None) -> dict[int, dict]:
    """Enrolments, completions, progress and quiz average per course (4 grouped queries)."""
    def scoped(query):
        return query if course_ids is None else query.where(Course.id.in_(course_ids))

    out: dict[int, dict] = defaultdict(lambda: {"lessons": 0, "enrollments": 0, "completions": 0, "done": 0, "quiz_average": None})
    for cid, n in _rows(scoped(db.select(Course.id, func.count(Lesson.id)).join(Module, Module.course_id == Course.id)
                               .join(Lesson, Lesson.module_id == Module.id)).group_by(Course.id)):
        out[cid]["lessons"] = n
    for cid, n, completed in _rows(scoped(db.select(Course.id, func.count(Enrollment.id), func.count(Enrollment.completed_at))
                                          .join(Enrollment, Enrollment.course_id == Course.id)).group_by(Course.id)):
        out[cid].update(enrollments=n, completions=completed)
    # Joined to enrolments, so a staff preview can never count as progress.
    for cid, n in _rows(scoped(
        db.select(Course.id, func.count(LessonProgress.id)).join(Module, Module.course_id == Course.id)
        .join(Lesson, Lesson.module_id == Module.id).join(LessonProgress, LessonProgress.lesson_id == Lesson.id)
        .join(Enrollment, (Enrollment.course_id == Course.id) & (Enrollment.user_id == LessonProgress.user_id))
    ).group_by(Course.id)):
        out[cid]["done"] = n
    best = _best_scores()
    for cid, average in _rows(scoped(
        db.select(Course.id, func.avg(best.c.best)).join(Module, Module.course_id == Course.id)
        .join(Lesson, Lesson.module_id == Module.id).join(Quiz, Quiz.lesson_id == Lesson.id).join(best, best.c.quiz_id == Quiz.id)
    ).group_by(Course.id)):
        out[cid]["quiz_average"] = round(float(average), 1)
    for numbers in out.values():
        numbers["completion_rate"] = percent(numbers["completions"], numbers["enrollments"])
        numbers["average_progress"] = percent(numbers["done"], numbers["lessons"] * numbers["enrollments"])
    return out


def _best_scores():
    return (
        db.select(QuizAttempt.quiz_id, QuizAttempt.user_id, func.max(QuizAttempt.percentage).label("best"))
        .group_by(QuizAttempt.quiz_id, QuizAttempt.user_id).subquery()
    )


EMPTY_COURSE = {"done": 0, "lessons": 0, "enrollments": 0, "completions": 0, "quiz_average": None, "completion_rate": None, "average_progress": None}


def _course_rows(owner_id=None) -> list[dict]:
    query = db.select(Course.id, Course.title, Course.status, User.full_name).outerjoin(User, User.id == Course.instructor_id).where(Course.deleted_at.is_(None))
    if owner_id is not None:
        query = query.where(Course.instructor_id == owner_id)
    rows = _rows(query)
    numbers = _course_numbers([r[0] for r in rows]) if rows else {}
    result = [{"id": i, "title": t, "status": s, "instructor": name, **numbers.get(i, EMPTY_COURSE)} for i, t, s, name in rows]
    return sorted(result, key=lambda r: (-r["enrollments"], r["title"].lower()))


# --------------------------------------------------------------------------- content waiting for someone
_CONTENT = (
    ("course", Course, Course.instructor_id, "courses"),
    ("lab", Lab, Lab.author_id, "labs"),
    ("challenge", Challenge, Challenge.author_id, "challenges"),
)


def _content_items(statuses, area: str, owner_id=None) -> list[dict]:
    """Courses, labs and challenges in these states with the latest review event, oldest first."""
    items = []
    for kind, model, owner, page in _CONTENT:
        query = (db.select(model.id, model.title, model.status, User.full_name).outerjoin(User, User.id == owner)
                 .where(model.deleted_at.is_(None), model.status.in_(statuses)))
        if owner_id is not None:
            query = query.where(owner == owner_id)
        found = _rows(query)
        if not found:
            continue
        latest = db.select(func.max(ContentApproval.id)).where(
            ContentApproval.content_type == kind, ContentApproval.content_id.in_([r[0] for r in found])).group_by(ContentApproval.content_id)
        events = {e.content_id: e for e in db.session.execute(db.select(ContentApproval).where(ContentApproval.id.in_(latest))).scalars()}
        for cid, title, status, author in found:
            event = events.get(cid)
            items.append({"type": kind, "id": cid, "title": title, "status": status, "author": author,
                          "note": event.note if event else "", "since": iso(event.created_at) if event else None,
                          "link": f"/app/{area}/{page}?edit={cid}"})
    return sorted(items, key=lambda i: i["since"] or "")


# --------------------------------------------------------------------------- admin dashboard
def _users_with_role(name: str):
    return (db.select(func.count(func.distinct(User.id))).join(user_roles, user_roles.c.user_id == User.id)
            .join(Role, Role.id == user_roles.c.role_id).where(Role.name == name, User.deleted_at.is_(None)))


def _solve_count() -> int:
    solved = db.select(ChallengeSubmission.user_id, ChallengeSubmission.challenge_id).where(ChallengeSubmission.is_correct.is_(True)).distinct().subquery()
    return _count(db.select(func.count()).select_from(solved))


def audit_rows(rows) -> list[dict]:
    """Audit entries with the actor's name (the table stores only the id)."""
    ids = {r.actor_id for r in rows if r.actor_id}
    names = dict(_rows(db.select(User.id, User.full_name).where(User.id.in_(ids))) if ids else [])
    return [{**r.to_dict(), "actor": names.get(r.actor_id)} for r in rows]


def admin_overview(days: int, offset_minutes: int = 0) -> dict:
    offset, first, since = _period(days, offset_minutes)
    alive = User.deleted_at.is_(None)
    joined = db.session.execute(db.select(User.created_at).where(alive, User.created_at >= since)).scalars().all()
    events = _activity_events(since)
    recent = db.session.execute(db.select(User).options(selectinload(User.roles)).where(alive).order_by(User.created_at.desc(), User.id.desc()).limit(5)).scalars().all()
    logs = db.session.execute(db.select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(8)).scalars().all()
    return {
        "days": days,
        "totals": {
            "users": _count(db.select(func.count(User.id)).where(alive)),
            "new_users": len(joined),
            "active_learners": len({user_id for rows in events.values() for user_id, _ in rows}),
            "instructors": _count(_users_with_role(RoleName.INSTRUCTOR.value)),
            "published_courses": _count(db.select(func.count(Course.id)).where(Course.status == PUBLISHED, Course.deleted_at.is_(None))),
            "enrollments": _count(db.select(func.count(Enrollment.id))),
            "active_labs": _count(db.select(func.count(LabSession.id)).where(LabSession.status.in_(LabSessionStatus.ACTIVE))),
            "challenges_solved": _solve_count(),
        },
        "registrations": _daily(joined, days, offset, first),
        "activity": _daily([at for rows in events.values() for _, at in rows], days, offset, first),
        "activity_by_type": {kind: len(rows) for kind, rows in events.items()},
        "recent_users": [{"id": u.id, "full_name": u.full_name, "roles": u.role_names, "is_active": u.is_active, "created_at": iso(u.created_at)} for u in recent],
        "recent_activity": audit_rows(logs),
        "review_queue": _content_items([ContentStatus.PENDING_REVIEW.value], "admin"),
    }


RETENTION_WEEKS = 8


def retention() -> dict:
    """Of the students who registered in a week, how many learned something 0, 1, 2 ... weeks after joining.

    Week 0 is each student's own first seven days. A cell is null until that
    week is over for the whole group, so young groups do not look worse.
    """
    now = utcnow()
    monday = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    start = monday - timedelta(weeks=RETENTION_WEEKS - 1)
    joined = {i: as_utc(at) for i, at in _rows(db.select(User.id, User.created_at).where(
        User.deleted_at.is_(None), User.created_at >= start, User.roles.any(Role.name == RoleName.STUDENT.value)))}
    active: dict[int, set] = defaultdict(set)
    for rows in _activity_events(start).values():
        for user_id, at in rows:
            if user_id in joined:
                active[user_id].add((as_utc(at) - joined[user_id]).days // 7)
    cohorts = []
    for n in range(RETENTION_WEEKS):
        begin = start + timedelta(weeks=n)
        members = [i for i, at in joined.items() if begin <= at < begin + timedelta(weeks=1)]
        weeks = []
        for k in range(RETENTION_WEEKS - n):
            over = begin + timedelta(weeks=k + 2) <= now
            count = sum(k in active[i] for i in members)
            weeks.append({"active": count, "percent": percent(count, len(members))} if over and members else None)
        cohorts.append({"week_start": begin.date().isoformat(), "students": len(members), "weeks": weeks})
    return {"cohorts": cohorts, "weeks": RETENTION_WEEKS}


# --------------------------------------------------------------------------- instructor dashboard
def instructor_overview(user, days: int, offset_minutes: int = 0) -> dict:
    """Only content owned by this user, also for admins."""
    offset, first, since = _period(days, offset_minutes)
    courses = _course_rows(owner_id=user.id)
    ids = [c["id"] for c in courses]
    enrolled = _rows(db.select(Enrollment.user_id, Enrollment.enrolled_at).where(Enrollment.course_id.in_(ids))) if ids else []
    enrollments, completions = len(enrolled), sum(c["completions"] for c in courses)
    slots = sum(c["lessons"] * c["enrollments"] for c in courses)
    done = sum(c["done"] for c in courses)
    return {
        "days": days,
        "totals": {
            "courses": len(courses),
            "published_courses": sum(c["status"] == PUBLISHED for c in courses),
            "learners": len({user_id for user_id, _ in enrolled}),
            "enrollments": enrollments,
            "completions": completions,
            "completion_rate": percent(completions, enrollments),
            "average_progress": percent(done, slots),
        },
        "enrollment_trend": _daily([at for _, at in enrolled if as_utc(at) >= since], days, offset, first),
        "courses": courses,
        "challenges": [{"id": c["id"], "title": c["title"], "status": c["status"], **c["stats"]}
                       for c in ctf_authoring_service.all_cards(user.id)],
        "labs": [{"id": x["id"], "title": x["title"], "status": x["status"], **x["usage"]}
                 for x in lab_authoring_service.all_cards(user.id)],
        "in_review": _content_items([ContentStatus.PENDING_REVIEW.value, ContentStatus.REJECTED.value], "instructor", owner_id=user.id),
    }


# --------------------------------------------------------------------------- one course
def course_analytics(user, course_id: int, days: int, offset_minutes: int = 0) -> dict:
    course = get_managed_course(user, course_id)
    offset, first, since = _period(days, offset_minutes)
    lessons = S.course_lessons(course)
    numbers = _course_numbers([course.id]).get(course.id, EMPTY_COURSE)
    learners = db.select(Enrollment.user_id).where(Enrollment.course_id == course.id)
    completed = dict(_rows(db.select(LessonProgress.lesson_id, func.count()).where(
        LessonProgress.lesson_id.in_([l.id for l in lessons]), LessonProgress.user_id.in_(learners)).group_by(LessonProgress.lesson_id)))
    quiz_ids = [l.quiz.id for l in lessons if l.quiz]
    attempts = dict(_rows(db.select(QuizAttempt.quiz_id, func.count()).where(QuizAttempt.quiz_id.in_(quiz_ids)).group_by(QuizAttempt.quiz_id)))
    passed = dict(_rows(db.select(QuizAttempt.quiz_id, func.count(func.distinct(QuizAttempt.user_id)))
                        .where(QuizAttempt.quiz_id.in_(quiz_ids), QuizAttempt.passed.is_(True)).group_by(QuizAttempt.quiz_id)))
    best = _best_scores()
    averages = {q: (n, round(float(avg), 1)) for q, n, avg in _rows(
        db.select(best.c.quiz_id, func.count(), func.avg(best.c.best)).where(best.c.quiz_id.in_(quiz_ids)).group_by(best.c.quiz_id))}

    def quiz_row(lesson):
        taken, average = averages.get(lesson.quiz.id, (0, None))
        return {"id": lesson.quiz.id, "title": lesson.quiz.title, "lesson": lesson.title, "attempts": attempts.get(lesson.quiz.id, 0),
                "learners": taken, "passed": passed.get(lesson.quiz.id, 0), "pass_rate": percent(passed.get(lesson.quiz.id, 0), taken), "average_best": average}

    enrolled = db.session.execute(db.select(Enrollment.enrolled_at).where(Enrollment.course_id == course.id, Enrollment.enrolled_at >= since)).scalars()
    return {
        "days": days,
        "course": {"id": course.id, "title": course.title, "status": course.status},
        "totals": numbers,
        "enrollment_trend": _daily(enrolled, days, offset, first),
        "lessons": [{"id": l.id, "title": l.title, "completed": completed.get(l.id, 0),
                     "percent": percent(completed.get(l.id, 0), numbers["enrollments"])} for l in lessons],
        "quizzes": [quiz_row(l) for l in lessons if l.quiz],
    }


LEARNER_STATUSES = ("needs_attention", "not_started", "in_progress", "completed")


def _learner_status(enrollment, done: int, now) -> str:
    if enrollment.completed_at is not None:
        return "completed"
    if now - as_utc(enrollment.last_activity_at or enrollment.enrolled_at) > timedelta(days=INACTIVE_DAYS):
        return "needs_attention"
    return "in_progress" if done else "not_started"


def course_learners(user, course_id: int, *, search=None, status=None, page=1, per_page=20) -> dict:
    course = get_managed_course(user, course_id)
    lessons = S.course_lessons(course)
    quiz_ids = [l.quiz.id for l in lessons if l.quiz]
    done = dict(_rows(db.select(LessonProgress.user_id, func.count()).where(LessonProgress.lesson_id.in_([l.id for l in lessons])).group_by(LessonProgress.user_id)))
    best = _best_scores()
    scores = dict(_rows(db.select(best.c.user_id, func.avg(best.c.best)).where(best.c.quiz_id.in_(quiz_ids)).group_by(best.c.user_id)))
    query = (db.select(Enrollment, User.full_name).join(User, User.id == Enrollment.user_id)
             .where(Enrollment.course_id == course.id, User.deleted_at.is_(None)))
    if search and search.strip():
        query = query.where(func.lower(User.full_name).contains(search.strip().lower(), autoescape=True))
    now = utcnow()
    items = []
    for enrollment, name in db.session.execute(query).unique().all():
        count = done.get(enrollment.user_id, 0)
        average = scores.get(enrollment.user_id)
        items.append({
            "id": enrollment.user_id, "full_name": name, "status": _learner_status(enrollment, count, now),
            "completed_lessons": count, "total_lessons": len(lessons), "progress_percent": round(100 * count / len(lessons)) if lessons else 0,
            "quiz_average": round(float(average), 1) if average is not None else None,
            "enrolled_at": iso(enrollment.enrolled_at), "last_activity_at": iso(enrollment.last_activity_at), "completed_at": iso(enrollment.completed_at),
        })
    summary = {s: sum(i["status"] == s for i in items) for s in LEARNER_STATUSES}
    if status:
        items = [i for i in items if i["status"] == status]
    items.sort(key=lambda i: (LEARNER_STATUSES.index(i["status"]), i["full_name"].lower(), i["id"]))
    total = len(items)
    return {"items": items[(page - 1) * per_page:page * per_page], "summary": summary, "inactive_days": INACTIVE_DAYS,
            "pagination": {"page": page, "per_page": per_page, "total": total, "pages": (total + per_page - 1) // per_page}}


def learner_detail(user, course_id: int, learner_id: int) -> dict:
    """Lesson by lesson progress of one enrolled learner, in this course only."""
    course = get_managed_course(user, course_id)
    row = db.session.execute(
        db.select(Enrollment, User.full_name).join(User, User.id == Enrollment.user_id)
        .where(Enrollment.course_id == course.id, Enrollment.user_id == learner_id, User.deleted_at.is_(None))
    ).unique().first()
    if row is None:
        raise ApiError(404, "not_found", "Learner not found in this course.")
    enrollment, name = row
    lessons = S.course_lessons(course)
    done = dict(_rows(db.select(LessonProgress.lesson_id, LessonProgress.completed_at).where(
        LessonProgress.user_id == learner_id, LessonProgress.lesson_id.in_([l.id for l in lessons]))))
    quizzes = {q: (n, best) for q, n, best in _rows(
        db.select(QuizAttempt.quiz_id, func.count(), func.max(QuizAttempt.percentage))
        .where(QuizAttempt.user_id == learner_id, QuizAttempt.quiz_id.in_([l.quiz.id for l in lessons if l.quiz])).group_by(QuizAttempt.quiz_id))}

    def lesson_row(lesson):
        attempts, best = quizzes.get(lesson.quiz.id, (0, None)) if lesson.quiz else (0, None)
        return {"id": lesson.id, "title": lesson.title, "completed_at": iso(done.get(lesson.id)), "has_quiz": lesson.quiz is not None,
                "quiz_attempts": attempts, "quiz_best": best}

    return {"id": learner_id, "full_name": name, "status": _learner_status(enrollment, len(done), utcnow()),
            "enrolled_at": iso(enrollment.enrolled_at), "last_activity_at": iso(enrollment.last_activity_at),
            "completed_at": iso(enrollment.completed_at), "lessons": [lesson_row(l) for l in lessons]}


# --------------------------------------------------------------------------- reports (admin)
def _report_courses():
    return _course_rows()


def _report_challenges():
    cards = ctf_authoring_service.all_cards()
    return sorted(({"title": c["title"], "category": c["category_label"], "difficulty": c["difficulty"], "status": c["status"], **c["stats"],
                    "success_rate": c["stats"]["success_rate"] if c["stats"]["participants"] else None} for c in cards),
                  key=lambda r: (-r["participants"], r["title"].lower()))


def _report_labs():
    minutes: dict[int, float] = defaultdict(float)
    for lab_id, start, end in _rows(db.select(LabSession.lab_id, LabSession.started_at, LabSession.ended_at).where(LabSession.ended_at.is_not(None))):
        minutes[lab_id] += (as_utc(end) - as_utc(start)).total_seconds() / 60
    failed = dict(_rows(db.select(LabSession.lab_id, func.count()).where(LabSession.status == LabSessionStatus.FAILED).group_by(LabSession.lab_id)))
    rows = [{"title": x["title"], "category": x["category_label"], "status": x["status"], **x["usage"], "failed": failed.get(x["id"], 0),
             "completion_rate": percent(x["usage"]["completed"], x["usage"]["sessions"]), "minutes": round(minutes[x["id"]])}
            for x in lab_authoring_service.all_cards()]
    return sorted(rows, key=lambda r: (-r["sessions"], r["title"].lower()))


def _report_students():
    def by_user(query):
        return dict(_rows(query))

    lessons = by_user(db.select(LessonProgress.user_id, func.count()).group_by(LessonProgress.user_id))
    enrolled = {u: (n, c) for u, n, c in _rows(db.select(Enrollment.user_id, func.count(), func.count(Enrollment.completed_at)).group_by(Enrollment.user_id))}
    best = _best_scores()
    quizzes = by_user(db.select(best.c.user_id, func.avg(best.c.best)).group_by(best.c.user_id))
    solved = by_user(db.select(ChallengeSubmission.user_id, func.count(func.distinct(ChallengeSubmission.challenge_id)))
                     .where(ChallengeSubmission.is_correct.is_(True)).group_by(ChallengeSubmission.user_id))
    labs = by_user(db.select(LabSession.user_id, func.count(func.distinct(LabSession.lab_id)))
                   .where(LabSession.status == LabSessionStatus.COMPLETED).group_by(LabSession.user_id))
    points = by_user(db.select(PointsTransaction.user_id, func.sum(PointsTransaction.amount)).group_by(PointsTransaction.user_id))
    users = _rows(db.select(User.id, User.full_name, User.email).where(User.deleted_at.is_(None), User.roles.any(Role.name == RoleName.STUDENT.value)))
    rows = [{"name": name, "email": email, "courses": enrolled.get(i, (0, 0))[0], "courses_completed": enrolled.get(i, (0, 0))[1],
             "lessons": lessons.get(i, 0), "quiz_average": round(float(quizzes[i]), 1) if i in quizzes else None,
             "challenges": solved.get(i, 0), "labs": labs.get(i, 0), "points": int(points.get(i, 0))} for i, name, email in users]
    return sorted(rows, key=lambda r: (-r["points"], -r["lessons"], r["name"].lower()))


def _report_instructors():
    by_owner = defaultdict(list)
    for owner, cid in _rows(db.select(Course.instructor_id, Course.id).where(Course.deleted_at.is_(None))):
        by_owner[owner].append(cid)
    numbers = _course_numbers()
    published = set(db.session.execute(db.select(Course.id).where(Course.status == PUBLISHED, Course.deleted_at.is_(None))).scalars())

    def owned(model):
        return dict(_rows(db.select(model.author_id, func.count()).where(model.status == PUBLISHED, model.deleted_at.is_(None)).group_by(model.author_id)))

    challenges, labs = owned(Challenge), owned(Lab)
    learners = dict(_rows(db.select(Course.instructor_id, func.count(func.distinct(Enrollment.user_id)))
                          .join(Enrollment, Enrollment.course_id == Course.id).where(Course.deleted_at.is_(None)).group_by(Course.instructor_id)))
    rows = []
    owners = set(by_owner) | set(challenges) | set(labs)
    for i, name in _rows(db.select(User.id, User.full_name).where(
            User.deleted_at.is_(None), User.roles.any(Role.name == RoleName.INSTRUCTOR.value) | User.id.in_([o for o in owners if o]))):
        mine = [numbers.get(c, EMPTY_COURSE) for c in by_owner.get(i, [])]
        enrollments, completions = sum(m["enrollments"] for m in mine), sum(m["completions"] for m in mine)
        rows.append({"name": name, "courses": len(mine), "published": sum(c in published for c in by_owner.get(i, [])), "learners": learners.get(i, 0),
                     "enrollments": enrollments, "completions": completions, "completion_rate": percent(completions, enrollments),
                     "challenges": challenges.get(i, 0), "labs": labs.get(i, 0)})
    return sorted(rows, key=lambda r: (-r["enrollments"], r["name"].lower()))


def _report_growth():
    months = Counter(as_utc(t).strftime("%Y-%m") for t in db.session.execute(db.select(User.created_at).where(User.deleted_at.is_(None))).scalars())
    if not months:
        return []
    rows, total = [], 0
    year, month = map(int, min(months).split("-"))
    last = max(max(months), utcnow().strftime("%Y-%m"))
    while f"{year}-{month:02d}" <= last:
        key = f"{year}-{month:02d}"
        total += months.get(key, 0)
        rows.append({"month": key, "new_users": months.get(key, 0), "total": total})
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return rows[::-1]


def _report_activity():
    offset, first, since = _period(90, 0)
    events = _activity_events(since)
    daily = {kind: _daily([at for _, at in rows], 90, offset, first) for kind, rows in events.items()}
    active = defaultdict(set)
    for rows in events.values():
        for user_id, at in rows:
            active[as_utc(at).date().isoformat()].add(user_id)
    days = [d["date"] for d in daily["lessons"]]
    return [{"date": d, "active": len(active[d]), **{kind: daily[kind][i]["count"] for kind in daily}} for i, d in enumerate(days)][::-1]


def _report_achievements():
    learners = _count(_users_with_role(RoleName.STUDENT.value))
    counts = dict(_rows(db.select(UserAchievement.achievement_id, func.count()).group_by(UserAchievement.achievement_id)))
    rows = db.session.execute(db.select(Achievement)).scalars()
    return sorted(({"title": a.title, "rule": f"{Metric.LABELS.get(a.metric, a.metric)}: {a.threshold}", "active": "yes" if a.is_active else "no", "points": a.points,
                    "earned": counts.get(a.id, 0), "earned_rate": percent(counts.get(a.id, 0), learners)} for a in rows), key=lambda r: (-r["earned"], r["title"]))


# name -> (title, [(key, column label)], function). Rates and scores end in "%" in the label.
REPORTS = {
    "courses": ("Course usage and completion", [
        ("title", "Course"), ("instructor", "Instructor"), ("status", "Status"), ("enrollments", "Enrolments"), ("completions", "Completed"),
        ("completion_rate", "Completion %"), ("average_progress", "Average progress %"), ("quiz_average", "Quiz average %")], _report_courses),
    "challenges": ("Challenge completion", [
        ("title", "Challenge"), ("category", "Category"), ("difficulty", "Difficulty"), ("status", "Status"), ("participants", "Learners"),
        ("attempts", "Attempts"), ("solves", "Solved"), ("success_rate", "Success %")], _report_challenges),
    "labs": ("Lab utilisation", [
        ("title", "Lab"), ("category", "Category"), ("status", "Status"), ("sessions", "Sessions"), ("learners", "Learners"), ("completed", "Completed"),
        ("completion_rate", "Completion %"), ("average_score", "Average score %"), ("minutes", "Minutes used"), ("failed", "Failed starts")], _report_labs),
    "students": ("Student performance", [
        ("name", "Student"), ("email", "E-mail"), ("courses", "Courses"), ("courses_completed", "Completed"), ("lessons", "Lessons"),
        ("quiz_average", "Quiz average %"), ("challenges", "Challenges"), ("labs", "Labs"), ("points", "Points")], _report_students),
    "instructors": ("Instructor performance", [
        ("name", "Instructor"), ("courses", "Courses"), ("published", "Published"), ("learners", "Learners"), ("enrollments", "Enrolments"),
        ("completions", "Completions"), ("completion_rate", "Completion %"), ("challenges", "Challenges"), ("labs", "Labs")], _report_instructors),
    "achievements": ("Achievements", [
        ("title", "Achievement"), ("rule", "Rule"), ("active", "Active"), ("points", "Bonus points"), ("earned", "Earned by"),
        ("earned_rate", "Share of students %")], _report_achievements),
    "growth": ("User growth by month", [("month", "Month (UTC)"), ("new_users", "New users"), ("total", "Total users")], _report_growth),
    "activity": ("Platform activity, last 90 days", [
        ("date", "Date (UTC)"), ("active", "Active learners"), ("lessons", "Lessons completed"), ("quizzes", "Quiz attempts"),
        ("flags", "Flag attempts"), ("labs", "Labs started")], _report_activity),
}


def _report(name: str):
    if name not in REPORTS:
        raise ApiError(404, "not_found", "Report not found.")
    title, columns, build = REPORTS[name]
    return title, columns, build()


def report(name: str) -> dict:
    title, columns, rows = _report(name)
    return {"name": name, "title": title, "columns": [{"key": k, "label": label} for k, label in columns],
            "rows": [{k: r[k] for k, _ in columns} for r in rows[:REPORT_ROWS]], "total": len(rows), "generated_at": iso(utcnow())}


def _csv_cell(value):
    """Text such as "=HYPERLINK(...)" (a user name, say) would run as a formula in Excel."""
    if value is None:
        return ""
    if isinstance(value, str) and value.lstrip()[:1] in ("=", "+", "-", "@") or isinstance(value, str) and value[:1] in ("\t", "\r"):
        return "'" + value
    return value


def report_csv(admin, name: str) -> str:
    _, columns, rows = _report(name)
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow([label for _, label in columns])
    for r in rows:
        writer.writerow([_csv_cell(r[k]) for k, _ in columns])
    audit_service.record("report.exported", actor_id=admin.id, target_type="report", target_id=name, details={"rows": len(rows)})
    db.session.commit()
    return "\ufeff" + out.getvalue()  # the marker makes Excel read UTF-8
