"""
FILE: tests/test_concurrency.py

PURPOSE:
    What happens when the same request arrives several times at once (double
    clicks, two tabs, a replayed token). Needs PostgreSQL, because in-memory
    SQLite has one connection and no row locks. Skipped otherwise; run with:

        $env:TEST_DATABASE_URL = "postgresql+psycopg://..."   (an EMPTY test database!)
        python -m pytest tests/test_concurrency.py
"""
import os
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func

from app.extensions import db
from app.models import Enrollment, LessonProgress, PasswordResetToken, QuizAttempt, RefreshToken, User
from app.services import auth_service
from app.utils.time import utcnow
from tests.conftest import PASSWORD, bearer, csrf, get_course, login, make_user, refresh_cookie
from tests.test_quizzes import LINUX, _correct_answers, _quiz_lesson, _wrong_answers

N = 5
postgres_only = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL", "").startswith("postgresql"), reason="needs TEST_DATABASE_URL (PostgreSQL)")


def together(app, url, headers, json=None, cookies=(), method="post"):
    """Send the same request N times at the same moment; return the status codes."""
    db.session.commit()  # end the test's own transaction
    barrier = threading.Barrier(N)

    def send(_):
        client = app.test_client()
        for name, value, path in cookies:
            client.set_cookie(name, value, path=path)
        barrier.wait(timeout=10)
        return client.open(url, method=method, headers=headers, json=json or {}).status_code

    with ThreadPoolExecutor(N) as pool:
        codes = Counter(pool.map(send, range(N)))
    db.session.expire_all()
    return codes


def count(model, **filters):
    return db.session.execute(db.select(func.count()).select_from(model).filter_by(**filters)).scalar_one()


def test_registration_that_loses_the_race_gets_409(client, monkeypatch):
    make_user(email="taken@example.com")
    monkeypatch.setattr(auth_service, "get_user_by_email", lambda email: None)  # the check ran too early
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Second One", "email": "taken@example.com", "password": PASSWORD, "confirm_password": PASSWORD})
    assert r.status_code == 409 and r.get_json()["error"]["code"] == "email_taken"


@postgres_only
def test_registration(app):
    make_user()  # also creates the roles, which the migration does in a real database
    body = {"full_name": "Asha", "email": "asha@example.com", "password": PASSWORD, "confirm_password": PASSWORD}
    assert together(app, "/api/v1/auth/register", {}, body) == {201: 1, 409: N - 1}
    assert count(User, email="asha@example.com") == 1


@postgres_only
def test_refresh_token_is_single_use(app, client):
    make_user()
    login(client)
    headers = csrf(client)
    cookies = [("ca_refresh", refresh_cookie(client).value, "/api/v1/auth"), ("ca_csrf", headers["X-CSRF-Token"], "/")]
    assert together(app, "/api/v1/auth/refresh", headers, cookies=cookies) == {200: 1, 401: N - 1}
    assert count(RefreshToken, revoked_at=None) == 1


@postgres_only
def test_password_reset_link_is_single_use(app):
    user = make_user()
    raw = auth_service._issue_one_time_token(PasswordResetToken, user, app.config["PASSWORD_RESET_TTL"])
    body = {"token": raw, "password": "An0therPassw0rd", "confirm_password": "An0therPassw0rd"}
    assert together(app, "/api/v1/auth/reset-password", {}, body) == {200: 1, 400: N - 1}


@postgres_only
def test_enrol_and_complete(app, client, seeded):
    user_id = make_user().id
    headers = bearer(login(client))
    codes = together(app, f"/api/v1/learning/courses/{LINUX}/enroll", headers)
    assert codes == {201: 1, 200: N - 1}
    assert count(Enrollment, user_id=user_id) == 1

    path = client.get("/api/v1/catalog/learning-paths").get_json()["data"]
    slug = (path.get("paths") or path.get("learning_paths") or path.get("items"))[0]["slug"]
    assert max(together(app, f"/api/v1/learning/paths/{slug}/enroll", headers)) < 300

    lesson = get_course(LINUX).modules[0].lessons[0]
    lesson_id = lesson.id
    assert together(app, f"/api/v1/learning/lessons/{lesson_id}/complete", headers) == {200: N}
    assert count(LessonProgress, user_id=user_id, lesson_id=lesson_id) == 1


@postgres_only
def test_quiz_attempt_limit_holds(app, client, seeded):
    user_id = make_user().id
    headers = bearer(login(client))
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=headers)
    quiz = _quiz_lesson().quiz
    quiz.max_attempts = 2
    quiz_id, wrong = quiz.id, _wrong_answers(quiz)
    codes = together(app, f"/api/v1/learning/quizzes/{quiz_id}/attempts", headers, {"answers": wrong})
    assert codes == {201: 2, 409: N - 2}
    assert count(QuizAttempt, user_id=user_id) == 2


@postgres_only
def test_passing_a_quiz_twice_at_once(app, client, seeded):
    user_id = make_user().id
    headers = bearer(login(client))
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=headers)
    quiz = _quiz_lesson().quiz
    codes = together(app, f"/api/v1/learning/quizzes/{quiz.id}/attempts", headers, {"answers": _correct_answers(quiz)})
    assert codes == {201: N}
    assert count(LessonProgress, user_id=user_id) == 1


@postgres_only
def test_quiz_save_and_review_happen_once(app, client):
    from tests.test_authoring import QUIZ, _build_course

    make_user(email="admin@example.com", roles=("admin",))
    headers = bearer(login(client, email="admin@example.com"))
    course_id, lesson_id = _build_course(client, headers)
    assert together(app, f"/api/v1/manage/lessons/{lesson_id}/quiz", headers, QUIZ, method="put") == {200: N}
    assert together(app, f"/api/v1/manage/courses/{course_id}/review", headers, {"decision": "approve"}) == {200: 1, 409: N - 1}


@postgres_only
def test_two_admins_cannot_remove_each_other(app):
    pair = [make_user(email=f"{n}@example.com", roles=("admin",)).id for n in ("a", "b")]
    tokens = [bearer(login(app.test_client(), email=f"{n}@example.com")) for n in ("a", "b")]
    db.session.commit()
    barrier = threading.Barrier(2)

    def deactivate(i):
        barrier.wait(timeout=10)
        return app.test_client().patch(f"/api/v1/admin/users/{pair[1 - i]}/status", headers=tokens[i], json={"is_active": False}).status_code

    with ThreadPoolExecutor(2) as pool:
        codes = sorted(pool.map(deactivate, range(2)))
    db.session.expire_all()
    assert codes[0] == 200 and codes[1] in (401, 403)
    assert count(User, is_active=True) == 1


@postgres_only
def test_badges_certificates_and_announcements_happen_once(app, client, seeded):
    from app.models import Announcement, Certificate, Notification, PointsTransaction, UserAchievement
    from app.services import achievement_service

    achievement_service.seed_defaults()
    user_id = make_user().id
    make_user(email="admin@example.com", roles=("admin",))
    headers, admin = bearer(login(client)), bearer(login(client, email="admin@example.com"))
    db.session.add(Enrollment(user_id=user_id, course_id=get_course(LINUX).id, completed_at=utcnow()))
    db.session.commit()
    assert together(app, "/api/v1/me/achievements", headers, method="get") == {200: N}
    assert count(Certificate, user_id=user_id) == 1
    assert count(UserAchievement, user_id=user_id) == 1 and count(PointsTransaction, user_id=user_id) == 1

    client.post("/api/v1/manage/announcements", json={"title": "Hello", "body": "Hi", "audience": "students"}, headers=admin)
    announcement_id = db.session.execute(db.select(Announcement.id)).scalar_one()
    assert together(app, f"/api/v1/manage/announcements/{announcement_id}/publish", admin) == {200: 1, 409: N - 1}
    assert count(Notification, user_id=user_id, type="announcement") == 1


@postgres_only
def test_a_class_starting_labs_together_fills_every_place(app):
    """Found by measuring real labs: everybody saw everybody else's reservation and nobody got in."""
    from app.models import LabSession
    from tests.lab_helpers import make_lab

    app.config["LAB_MAX_CONCURRENT_SESSIONS"] = 2
    make_lab()
    for i in range(N):
        make_user(email=f"s{i}@example.com")
    tokens = [bearer(login(app.test_client(), email=f"s{i}@example.com")) for i in range(N)]
    db.session.commit()
    barrier = threading.Barrier(N)

    def start(headers):
        barrier.wait(timeout=10)
        return app.test_client().post("/api/v1/labs/catalog/demo-lab/start", headers=headers, json={}).status_code

    with ThreadPoolExecutor(N) as pool:
        codes = Counter(pool.map(start, tokens))
    db.session.expire_all()
    assert codes == {201: 2, 503: N - 2}
    assert count(LabSession) == 2
