"""
FILE: tests/test_query_count.py

PURPOSE:
    Performance guard that does not depend on the speed of the computer. A
    list page must send the same number of SQL statements for 3 rows as for
    12. If the number grows with the data, there is an "N+1" problem: one
    extra query per row, unnoticed with test data and slow in real life.

IF A TEST FAILS:
    Load the related rows together with the list (selectinload / a join).
    `python tools/load_test.py profile` shows time and statements per page.
"""
import pytest
from sqlalchemy import event

from app.extensions import db
from app.models import (Achievement, Announcement, AuditLog, Certificate, Challenge, ChallengeHint, ChallengeSubmission, Course, Enrollment, Lab, LabSession,
                        LabTask, Lesson, LessonProgress, Module, Notification, PointsTransaction, Quiz, User, UserAchievement)
from app.utils.time import utcnow
from tests.conftest import bearer, login, make_user

LEARNER_PAGES = [
    "/me/dashboard", "/me/profile", "/me/achievements", "/me/certificates", "/me/announcements", "/me/analytics", "/me/notifications", "/auth/sessions",
    "/catalog/courses?per_page=50", "/learning/enrollments", "/ctf/challenges", "/ctf/leaderboard", "/ctf/submissions", "/ctf/points", "/labs/catalog", "/labs/sessions",
]
STAFF_PAGES = [
    "/admin/users?per_page=50", "/admin/audit-logs", "/analytics/admin/overview", "/analytics/admin/retention", "/analytics/instructor/overview",
    "/manage/courses", "/manage/challenges", "/manage/labs", "/manage/announcements", "/manage/certificates", "/manage/achievements",
    *[f"/analytics/admin/reports/{n}" for n in ("courses", "challenges", "labs", "students", "instructors", "growth", "activity", "achievements")],
]


def add_rows(start, stop, learner, teacher):
    now = utcnow()
    for i in range(start, stop):
        author = make_user(f"author{i}@example.com", ("instructor",))
        other = make_user(f"other{i}@example.com")
        course = Course(slug=f"c{i}", title=f"C{i}", summary="s", description="d", instructor_id=author.id, status="published", published_at=now)
        course.modules = [Module(title="M", position=1, lessons=[
            Lesson(title="A", position=1, quiz=Quiz(title="Q")), Lesson(title="B", position=2)])]
        challenge = Challenge(slug=f"x{i}", title=f"X{i}", summary="s", description="d", category="web", difficulty="easy", points=10, flag_hash="x",
                              author_id=author.id, status="published", published_at=now, hints=[ChallengeHint(position=1, content="h", cost=1)])
        lab = Lab(slug=f"l{i}", title=f"L{i}", summary="s", description="d", category="linux", difficulty="beginner", template_key="linux-files", author_id=author.id,
                  status="published", published_at=now, tasks=[LabTask(position=1, title="T", instructions="p", points=5, answer_hash="x")])
        badge = Achievement(slug=f"b{i}", title=f"B{i}", description="d", category="learning", metric="lessons_completed", threshold=1000 + i, points=1)
        db.session.add_all([course, challenge, lab, badge])
        db.session.flush()
        lessons = course.modules[0].lessons
        for user in (learner, other):
            db.session.add_all([
                Enrollment(user_id=user.id, course_id=course.id), LessonProgress(user_id=user.id, lesson_id=lessons[0].id, completed_at=now),
                ChallengeSubmission(user_id=user.id, challenge_id=challenge.id, is_correct=True, points_awarded=10),
                PointsTransaction(user_id=user.id, amount=10, reason="challenge_solved", source_type="challenge", source_id=challenge.id, description="x"),
                LabSession(public_id=f"s{i}-{user.id}", user_id=user.id, lab_id=lab.id, status="completed", started_at=now, ended_at=now, expires_at=now),
                Certificate(code=f"CA-{i}-{user.id}", user_id=user.id, course_id=course.id, learner_name="N", course_title="T", completed_at=now),
                UserAchievement(user_id=user.id, achievement_id=badge.id, value=1), Notification(user_id=user.id, type="account", title="n"),
            ])
        db.session.add_all([
            Announcement(title=f"A{i}", body="b", audience="everyone", status="published", published_at=now, author_id=author.id),
            Announcement(title=f"CA{i}", body="b", audience="course", course_id=course.id, status="published", published_at=now, author_id=author.id),
            AuditLog(action="auth.login", actor_id=other.id),
        ])
    db.session.commit()


@pytest.fixture()
def count_statements(app, client):
    log = []
    event.listen(db.engine, "before_cursor_execute", lambda *args: log.append(args[2]))

    def count(path, token):
        client.get(f"/api/v1{path}", headers=bearer(token))  # the first visit may award badges or store settings
        db.session.expunge_all()  # the test shares one session; a real request starts with an empty one
        log.clear()
        response = client.get(f"/api/v1{path}", headers=bearer(token))
        assert response.status_code == 200, (path, response.get_json())
        return len(log)

    return count


def test_statement_count_does_not_grow_with_the_data(client, count_statements):
    learner, admin = make_user(), make_user("admin@example.com", ("admin", "instructor"))
    pages = [(p, login(client)) for p in LEARNER_PAGES] + [(p, login(client, "admin@example.com")) for p in STAFF_PAGES]
    add_rows(0, 3, learner, admin)
    few = {path: count_statements(path, token) for path, token in pages}
    learner, admin = db.session.merge(learner), db.session.merge(admin)
    add_rows(3, 12, learner, admin)
    many = {path: count_statements(path, token) for path, token in pages}
    assert {path: (few[path], many[path]) for path in few if many[path] > few[path]} == {}
    assert {path: n for path, n in many.items() if n > 45} == {}
