"""Public catalogue: only published content, no lesson bodies, filters, progress for logged-in users."""
from app.extensions import db
from app.models import ContentStatus
from tests.conftest import bearer, get_course, login, make_user

LINUX = "linux-command-line-fundamentals"


def test_seed_is_idempotent(app, seeded):
    from app.seed.sample_content import seed

    assert seed(seeded) == []


def test_lists_published_courses_anonymously(client, seeded):
    data = client.get("/api/v1/catalog/courses").get_json()["data"]
    assert data["pagination"]["total"] == 2
    card = next(c for c in data["items"] if c["slug"] == LINUX)
    assert card["lesson_count"] == 4 and card["module_count"] == 2 and card["quiz_count"] == 2
    assert card["instructor"]["full_name"] == "Ivy Instructor"
    assert "email" not in card["instructor"]
    assert card["enrollment"] is None


def test_drafts_are_hidden(client, seeded):
    get_course(LINUX).status = ContentStatus.DRAFT.value
    db.session.commit()
    slugs = [c["slug"] for c in client.get("/api/v1/catalog/courses").get_json()["data"]["items"]]
    assert LINUX not in slugs
    assert client.get(f"/api/v1/catalog/courses/{LINUX}").status_code == 404


def test_search_filter_and_sort(client, seeded):
    found = client.get("/api/v1/catalog/courses?search=tcp").get_json()["data"]["items"]
    assert [c["slug"] for c in found] == ["networking-essentials-tcp-ip"]
    linux = client.get("/api/v1/catalog/courses?category=linux").get_json()["data"]["items"]
    assert [c["slug"] for c in linux] == [LINUX]
    titles = [c["title"] for c in client.get("/api/v1/catalog/courses?sort=title").get_json()["data"]["items"]]
    assert titles == sorted(titles)
    assert client.get("/api/v1/catalog/courses?difficulty=expert").status_code == 422


def test_course_detail_has_syllabus_but_no_content(client, seeded):
    course = client.get(f"/api/v1/catalog/courses/{LINUX}").get_json()["data"]["course"]
    assert course["prerequisites"]
    lessons = [l for m in course["syllabus"] for l in m["lessons"]]
    assert len(lessons) == 4
    assert all("content" not in l for l in lessons)
    assert course["learning_paths"] == [{"slug": "cyber-foundations", "title": "Cyber Foundations"}]


def test_learning_paths(client, seeded):
    paths = client.get("/api/v1/catalog/learning-paths").get_json()["data"]["learning_paths"]
    assert paths[0]["course_count"] == 2
    detail = client.get("/api/v1/catalog/learning-paths/cyber-foundations").get_json()["data"]["learning_path"]
    assert [c["slug"] for c in detail["courses"]] == [LINUX, "networking-essentials-tcp-ip"]


def test_logged_in_user_sees_own_progress(client, seeded):
    make_user()
    token = login(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    card = next(c for c in client.get("/api/v1/catalog/courses", headers=bearer(token)).get_json()["data"]["items"] if c["slug"] == LINUX)
    assert card["enrollment"]["enrolled"] is True and card["enrollment"]["progress_percent"] == 0
