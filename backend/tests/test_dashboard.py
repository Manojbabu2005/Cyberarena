"""Student dashboard: statistics, activity, streaks, recommendations — all from real data."""
from datetime import date, timedelta

from app.extensions import db
from app.models import LessonProgress
from app.services.dashboard_service import _local_date, streaks
from app.utils.time import utcnow
from tests.conftest import bearer, get_course, login, make_user

LINUX = "linux-command-line-fundamentals"
NET = "networking-essentials-tcp-ip"


def _lessons(slug):
    return [l for m in get_course(slug).modules for l in m.lessons]


def _student(client):
    user = make_user()
    return user, login(client)


def _dash(client, token, offset=0):
    response = client.get(f"/api/v1/me/dashboard?utc_offset_minutes={offset}", headers=bearer(token))
    assert response.status_code == 200, response.get_json()
    return response.get_json()["data"]["dashboard"]


def test_dashboard_requires_login(client):
    assert client.get("/api/v1/me/dashboard").status_code == 401


def test_new_student_dashboard_is_empty_but_honest(client, seeded):
    _, token = _student(client)
    dash = _dash(client, token)
    assert dash["stats"]["enrolled_courses"] == 0
    assert dash["stats"]["completed_lessons"] == 0
    assert dash["stats"]["quiz"]["average_best_score"] is None
    assert dash["streak"] == {"current_days": 0, "longest_days": 0, "active_today": False}
    assert len(dash["activity"]) == 14 and all(d["lessons"] == 0 for d in dash["activity"])
    assert dash["recent_activity"] == [] and dash["courses"] == [] and dash["resume"] is None
    # Recommends real published courses, beginner first
    assert {c["slug"] for c in dash["recommendations"]} == {LINUX, NET}
    # Features of later phases are announced, not faked
    assert dash["achievements"]["level"]["level"] == 1 and dash["achievements"]["earned_count"] == 0 and dash["announcements"] == []


def test_dashboard_reflects_learning(client, seeded):
    _, token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    first, quiz_lesson = _lessons(LINUX)[0], _lessons(LINUX)[1]
    client.post(f"/api/v1/learning/lessons/{first.id}/complete", headers=bearer(token))
    quiz = quiz_lesson.quiz
    wrong = {str(q.id): [next(o.id for o in q.options if not o.is_correct)] for q in quiz.questions}
    right = {str(q.id): [o.id for o in q.options if o.is_correct] for q in quiz.questions}
    client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": wrong}, headers=bearer(token))
    client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": right}, headers=bearer(token))

    dash = _dash(client, token)
    stats = dash["stats"]
    assert stats["enrolled_courses"] == 1 and stats["active_courses"] == 1 and stats["completed_courses"] == 0
    assert stats["completed_lessons"] == 2 and stats["pending_lessons"] == 2
    assert stats["overall_progress_percent"] == 50
    assert stats["learning_minutes"] == first.estimated_minutes + quiz_lesson.estimated_minutes
    assert stats["quiz"] == {"attempts": 2, "quizzes_attempted": 1, "quizzes_passed": 1, "average_best_score": 100.0}
    assert dash["streak"]["current_days"] == 1 and dash["streak"]["active_today"] is True
    assert dash["activity"][-1]["lessons"] == 2 and dash["activity"][-1]["quizzes"] == 2
    types = [e["type"] for e in dash["recent_activity"]]
    assert {"lesson_completed", "quiz_passed", "quiz_attempted", "enrolled"} <= set(types)
    assert dash["courses"][0]["slug"] == LINUX and dash["courses"][0]["enrollment"]["progress_percent"] == 50
    assert dash["resume"]["course_slug"] == LINUX
    # Enrolled course is not recommended; the other course in the same path is
    rec = dash["recommendations"]
    assert [c["slug"] for c in rec] == [NET]
    assert rec[0]["reason"] == "Next in a learning path you follow"
    unread_titles = [n["title"] for n in dash["notifications"]["recent"]]
    assert any(t.startswith("Quiz passed") for t in unread_titles)
    assert dash["notifications"]["unread_count"] >= 3  # enrolment + 2 quiz results


def test_streak_counts_consecutive_days_from_stored_activity(client, seeded):
    user, token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    lessons = [l for l in _lessons(LINUX) if l.quiz is None]
    now = utcnow()
    for lesson, days_ago in zip(lessons, (1, 2)):
        db.session.add(LessonProgress(user_id=user.id, lesson_id=lesson.id, completed_at=now - timedelta(days=days_ago)))
    db.session.commit()
    dash = _dash(client, token)
    assert dash["streak"] == {"current_days": 2, "longest_days": 2, "active_today": False}


def test_streak_rules():
    today = date(2026, 12, 22)
    d = lambda n: today - timedelta(days=n)  # noqa: E731
    assert streaks(set(), today)["current_days"] == 0
    assert streaks({d(0), d(1), d(2)}, today) == {"current_days": 3, "longest_days": 3, "active_today": True}
    # Yesterday still counts: the learner can keep the streak today
    assert streaks({d(1), d(2)}, today)["current_days"] == 2
    # A gap of a full day breaks it
    assert streaks({d(2), d(3)}, today)["current_days"] == 0
    assert streaks({d(0), d(5), d(6), d(7), d(8)}, today) == {"current_days": 1, "longest_days": 4, "active_today": True}


def test_days_use_learners_time_zone():
    from datetime import datetime, timezone

    late_utc = datetime(2026, 12, 21, 20, 0, tzinfo=timezone.utc)  # 01:30 on the 22nd in India
    assert _local_date(late_utc, timedelta(0)) == date(2026, 12, 21)
    assert _local_date(late_utc, timedelta(minutes=330)) == date(2026, 12, 22)


def test_offset_is_validated(client):
    make_user()
    token = login(client)
    assert client.get("/api/v1/me/dashboard?utc_offset_minutes=5000", headers=bearer(token)).status_code == 422


def test_dashboard_only_shows_own_data(client, app, seeded):
    _, token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    client.post(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}/complete", headers=bearer(token))
    make_user(email="other@example.com")
    other = app.test_client()
    dash = _dash(other, login(other, email="other@example.com"))
    assert dash["stats"]["completed_lessons"] == 0 and dash["recent_activity"] == []
