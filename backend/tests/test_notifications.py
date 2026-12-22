"""Notification subsystem: events create messages, read state, ownership, preferences."""
from tests.conftest import PASSWORD, bearer, get_course, login, make_user

LINUX = "linux-command-line-fundamentals"


def _list(client, token, **params):
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return client.get(f"/api/v1/me/notifications?{query}", headers=bearer(token)).get_json()["data"]


def _student(client):
    make_user()
    return login(client)


def _quiz():
    lesson = [l for m in get_course(LINUX).modules for l in m.lessons][1]
    return lesson.quiz


def test_enrolment_and_quiz_create_notifications(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    quiz = _quiz()
    client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": {}}, headers=bearer(token))
    data = _list(client, token)
    titles = [n["title"] for n in data["items"]]
    assert titles[0].startswith("Quiz not passed")
    assert "Enrolled in Linux Command Line Fundamentals" in titles
    assert data["unread_count"] == 2
    assert data["items"][1]["link"] == f"/app/student/learn/{LINUX}"


def test_lesson_completion_notifications_are_off_by_default(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    first = get_course(LINUX).modules[0].lessons[0]
    client.post(f"/api/v1/learning/lessons/{first.id}/complete", headers=bearer(token))
    assert not any(n["type"] == "lesson_completed" for n in _list(client, token)["items"])


def test_read_state_and_unread_filter(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    client.post("/api/v1/learning/paths/cyber-foundations/enroll", headers=bearer(token))
    items = _list(client, token)["items"]
    assert len(items) == 2
    marked = client.post(f"/api/v1/me/notifications/{items[0]['id']}/read", json={}, headers=bearer(token)).get_json()["data"]["notification"]
    assert marked["is_read"] is True and marked["read_at"]
    assert client.get("/api/v1/me/notifications/unread-count", headers=bearer(token)).get_json()["data"]["unread_count"] == 1
    assert len(_list(client, token, unread_only="true")["items"]) == 1
    # mark unread again, then all read
    client.post(f"/api/v1/me/notifications/{items[0]['id']}/read", json={"read": False}, headers=bearer(token))
    assert client.post("/api/v1/me/notifications/read-all", headers=bearer(token)).get_json()["data"]["updated"] == 2
    assert _list(client, token)["unread_count"] == 0


def test_cannot_touch_other_users_notifications(client, app, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    nid = _list(client, token)["items"][0]["id"]
    make_user(email="mallory@example.com")
    other = app.test_client()
    other_token = login(other, email="mallory@example.com")
    assert other.post(f"/api/v1/me/notifications/{nid}/read", json={}, headers=bearer(other_token)).status_code == 404
    assert other.delete(f"/api/v1/me/notifications/{nid}", headers=bearer(other_token)).status_code == 404
    assert _list(other, other_token)["items"] == []
    # owner can delete
    assert client.delete(f"/api/v1/me/notifications/{nid}", headers=bearer(token)).status_code == 200
    assert _list(client, token)["items"] == []


def test_preferences(client, seeded):
    token = _student(client)
    prefs = client.get("/api/v1/me/notification-preferences", headers=bearer(token)).get_json()["data"]["preferences"]
    by_type = {p["type"]: p for p in prefs}
    assert by_type["account"]["mandatory"] is True and by_type["lesson_completed"]["enabled"] is False
    saved = client.put("/api/v1/me/notification-preferences", json={"preferences": {"quiz_result": False, "enrollment": False}}, headers=bearer(token))
    assert saved.status_code == 200
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    client.post(f"/api/v1/learning/quizzes/{_quiz().id}/attempts", json={"answers": {}}, headers=bearer(token))
    assert _list(client, token)["items"] == []
    # Security notifications cannot be switched off; unknown types rejected
    assert client.put("/api/v1/me/notification-preferences", json={"preferences": {"account": False}}, headers=bearer(token)).status_code == 422
    assert client.put("/api/v1/me/notification-preferences", json={"preferences": {"spam": True}}, headers=bearer(token)).status_code == 422


def test_password_change_notifies(client):
    make_user()
    token = login(client)
    from tests.conftest import csrf

    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": "An0therStrongOne", "confirm_password": "An0therStrongOne"},
        headers={**bearer(token), **csrf(client)},
    )
    assert response.status_code == 200, response.get_json()
    new_token = login(client, password="An0therStrongOne")
    assert _list(client, new_token)["items"][0]["title"] == "Your password was changed"


def test_course_review_notifies_admins_and_instructor(client, app):
    make_user(email="ivy@example.com", roles=("instructor",))
    make_user(email="admin@example.com", roles=("admin",))
    ivy_client, admin_client = app.test_client(), app.test_client()
    ivy, admin = bearer(login(ivy_client, email="ivy@example.com")), bearer(login(admin_client, email="admin@example.com"))
    cid = ivy_client.post("/api/v1/manage/courses", json={"title": "Log Analysis"}, headers=ivy).get_json()["data"]["course"]["id"]
    mid = ivy_client.post(f"/api/v1/manage/courses/{cid}/modules", json={"title": "M"}, headers=ivy).get_json()["data"]["course"]["modules"][0]["id"]
    ivy_client.post(f"/api/v1/manage/modules/{mid}/lessons", json={"title": "L", "content": "x"}, headers=ivy)
    ivy_client.post(f"/api/v1/manage/courses/{cid}/submit", json={"note": "please review"}, headers=ivy)
    assert _list(admin_client, admin["Authorization"].split()[1])["items"][0]["title"] == "Course submitted for review: Log Analysis"
    admin_client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "reject", "note": "Add examples"}, headers=admin)
    note = _list(ivy_client, ivy["Authorization"].split()[1])["items"][0]
    assert note["title"] == "Course needs changes: Log Analysis" and note["body"] == "Add examples"


def test_notifications_require_login(client):
    assert client.get("/api/v1/me/notifications").status_code == 401
    assert client.get("/api/v1/me/notifications/unread-count").status_code == 401
