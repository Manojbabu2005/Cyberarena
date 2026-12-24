"""Announcements reach the right people once; instructors only reach their own learners."""
from datetime import timedelta

import pytest

from app.extensions import db
from app.models import Announcement, Notification
from app.utils.time import iso, utcnow
from tests.conftest import bearer, get_course, login, make_user
from tests.test_quizzes import LINUX

URL = "/api/v1/manage/announcements"


@pytest.fixture()
def people(client, seeded):
    make_user(email="admin@example.com", roles=("admin",))
    make_user(email="ian@example.com", roles=("instructor",))
    make_user(email="amy@example.com")
    make_user(email="bob@example.com")
    make_user(email="gone@example.com", active=False)
    heads = {n: bearer(login(client, f"{n}@example.com")) for n in ("admin", "instructor", "ian", "amy", "bob")}
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=heads["amy"])
    return heads


def draft(client, headers, expect=201, **extra):
    r = client.post(URL, json={"title": "Maintenance", "body": "Tonight at **ten**.", "audience": "everyone", **extra}, headers=headers)
    assert r.status_code == expect, r.get_json()
    return r.get_json()["data"]["announcement"]["id"] if expect == 201 else r.get_json()["error"]


def publish(client, headers, announcement_id, status=200):
    r = client.post(f"{URL}/{announcement_id}/publish", headers=headers)
    assert r.status_code == status, r.get_json()
    return r.get_json().get("data")


def seen(client, headers):
    return [a["title"] for a in client.get("/api/v1/me/announcements", headers=headers).get_json()["data"]["announcements"]]


def notified():
    return {n.user_id for n in db.session.execute(db.select(Notification).where(Notification.type.in_(["announcement", "course_announcement"]))).scalars()}


def test_access(client, people):
    for method, path in (("get", URL), ("post", URL), ("patch", f"{URL}/1"), ("post", f"{URL}/1/publish"), ("post", f"{URL}/1/withdraw"), ("delete", f"{URL}/1")):
        assert client.open(path, method=method, json={}).status_code == 401
        assert client.open(path, method=method, json={}, headers=people["amy"]).status_code == 403


def test_platform_announcement_lifecycle(client, people):
    admin = people["admin"]
    aid = draft(client, admin)
    assert seen(client, people["amy"]) == []  # a draft is invisible
    assert publish(client, admin, aid)["notified"] == 4  # active users except the author
    publish(client, admin, aid, 409)
    assert len(notified()) == 4 and seen(client, people["bob"]) == ["Maintenance"]
    assert client.patch(f"{URL}/{aid}", json={"title": "Maintenance moved"}, headers=admin).status_code == 200
    assert client.patch(f"{URL}/{aid}", json={"audience": "students"}, headers=admin).status_code == 409
    assert client.delete(f"{URL}/{aid}", headers=admin).status_code == 409
    assert seen(client, people["amy"]) == ["Maintenance moved"]
    dash = client.get("/api/v1/me/dashboard", headers=people["amy"]).get_json()["data"]["dashboard"]
    assert dash["announcements"][0]["title"] == "Maintenance moved"
    assert client.post(f"{URL}/{aid}/withdraw", headers=admin).status_code == 200
    assert seen(client, people["amy"]) == [] and client.patch(f"{URL}/{aid}", json={"title": "Back"}, headers=admin).status_code == 409


def test_role_audience_and_expiry(client, people):
    admin = people["admin"]
    publish(client, admin, draft(client, admin, title="For staff", audience="instructors"))
    aid = draft(client, admin, title="For students", audience="students", expires_at=iso(utcnow() + timedelta(days=1)))
    publish(client, admin, aid)
    assert seen(client, people["ian"]) == ["For staff"] and seen(client, people["amy"]) == ["For students"]
    db.session.get(Announcement, aid).expires_at = utcnow() - timedelta(minutes=1)
    db.session.commit()
    assert seen(client, people["amy"]) == []
    late = draft(client, admin, expires_at=iso(utcnow() - timedelta(days=1)))
    publish(client, admin, late, 422)


def test_instructor_reaches_only_own_learners(client, people):
    ivy, ian = people["instructor"], people["ian"]
    course_id = get_course(LINUX).id
    draft(client, ivy, 403)
    draft(client, ivy, 403, audience="students")
    draft(client, ian, 422, audience="course", course_id=course_id)
    draft(client, people["admin"], 422, audience="course")
    draft(client, people["admin"], 422, course_id=course_id)
    aid = draft(client, ivy, title="New lab", audience="course", course_id=course_id)
    for path, method in ((f"{URL}/{aid}", "patch"), (f"{URL}/{aid}/publish", "post"), (f"{URL}/{aid}", "delete")):
        assert client.open(path, method=method, json={}, headers=ian).status_code == 404
    assert client.patch(f"{URL}/{aid}", json={"audience": "everyone", "course_id": None}, headers=ivy).status_code == 403
    assert publish(client, ivy, aid)["notified"] == 1
    assert seen(client, people["amy"]) == ["New lab"] and seen(client, people["bob"]) == []
    listing = client.get(URL, headers=ian).get_json()["data"]
    assert listing["announcements"] == [] and listing["courses"] == [] and [a["key"] for a in listing["audiences"]] == ["course"]
    course = get_course(LINUX)
    course.status = "draft"
    db.session.commit()
    assert seen(client, people["amy"]) == []
    publish(client, ivy, draft(client, ivy, audience="course", course_id=course_id), 409)


def test_opt_out_and_validation(client, people):
    client.put("/api/v1/me/notification-preferences", json={"preferences": {"announcement": False}}, headers=people["amy"])
    aid = draft(client, people["admin"])
    assert publish(client, people["admin"], aid)["notified"] == 3
    assert seen(client, people["amy"]) == ["Maintenance"]  # no notification, still on the page
    for bad in ({"title": "x"}, {"body": "  "}, {"audience": "admins"}, {"status": "published"}, {"expires_at": "2027-01-01T00:00:00"}):
        draft(client, people["admin"], 422, **bad)
    gone = draft(client, people["admin"])
    assert client.delete(f"{URL}/{gone}", headers=people["admin"]).status_code == 200
