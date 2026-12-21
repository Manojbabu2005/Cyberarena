"""Enrolment, lesson access control, completion and resume."""
from app.extensions import db
from app.models import ContentStatus
from tests.conftest import bearer, get_course, login, make_user

LINUX = "linux-command-line-fundamentals"


def _lessons(slug):
    course = get_course(slug)
    return [l for m in course.modules for l in m.lessons]


def _student(client):
    make_user()
    return login(client)


def test_enroll_is_idempotent(client, seeded):
    token = _student(client)
    first = client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    second = client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    assert first.status_code == 201 and second.status_code == 200
    assert len(client.get("/api/v1/learning/enrollments", headers=bearer(token)).get_json()["data"]["courses"]) == 1


def test_enroll_requires_login_and_published_course(client, seeded):
    assert client.post(f"/api/v1/learning/courses/{LINUX}/enroll").status_code == 401
    token = _student(client)
    get_course(LINUX).status = ContentStatus.DRAFT.value
    db.session.commit()
    assert client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token)).status_code == 404


def test_lesson_requires_enrollment(client, seeded):
    token = _student(client)
    lesson = _lessons(LINUX)[0]
    response = client.get(f"/api/v1/learning/lessons/{lesson.id}", headers=bearer(token))
    assert response.status_code == 403 and response.get_json()["error"]["code"] == "not_enrolled"
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    body = client.get(f"/api/v1/learning/lessons/{lesson.id}", headers=bearer(token)).get_json()["data"]["lesson"]
    assert "shell" in body["content"].lower()
    assert body["previous"] is None and body["next"]["id"] == _lessons(LINUX)[1].id
    assert body["position"] == {"number": 1, "total": 4}


def test_unpublished_course_lessons_are_404_for_students(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    get_course(LINUX).status = ContentStatus.DRAFT.value
    db.session.commit()
    assert client.get(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}", headers=bearer(token)).status_code == 404


def test_instructor_can_preview_own_course_without_enrolling(client, seeded):
    token = login(client, email="instructor@example.com")
    body = client.get(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}", headers=bearer(token)).get_json()["data"]["lesson"]
    assert body["preview"] is True
    assert client.post(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}/complete", headers=bearer(token)).status_code == 400


def test_other_instructor_cannot_preview(client, seeded):
    make_user(email="other@example.com", roles=("instructor",))
    token = login(client, email="other@example.com")
    assert client.get(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}", headers=bearer(token)).status_code == 403


def test_complete_lesson_and_progress(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    first = _lessons(LINUX)[0]
    response = client.post(f"/api/v1/learning/lessons/{first.id}/complete", headers=bearer(token))
    assert response.status_code == 200
    progress = response.get_json()["data"]["enrollment"]
    assert progress["completed_lessons"] == 1 and progress["progress_percent"] == 25
    # Idempotent
    again = client.post(f"/api/v1/learning/lessons/{first.id}/complete", headers=bearer(token)).get_json()["data"]["enrollment"]
    assert again["completed_lessons"] == 1


def test_quiz_lesson_cannot_be_completed_manually(client, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    quiz_lesson = _lessons(LINUX)[1]
    response = client.post(f"/api/v1/learning/lessons/{quiz_lesson.id}/complete", headers=bearer(token))
    assert response.status_code == 409 and response.get_json()["error"]["code"] == "quiz_required"


def test_resume_returns_last_opened_lesson(client, seeded):
    token = _student(client)
    assert client.get("/api/v1/learning/resume", headers=bearer(token)).get_json()["data"]["resume"] is None
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    third = _lessons(LINUX)[2]
    client.get(f"/api/v1/learning/lessons/{third.id}", headers=bearer(token))
    resume = client.get("/api/v1/learning/resume", headers=bearer(token)).get_json()["data"]["resume"]
    assert resume == {"course_slug": LINUX, "course_title": "Linux Command Line Fundamentals", "lesson_id": third.id}
    outline = client.get(f"/api/v1/learning/courses/{LINUX}", headers=bearer(token)).get_json()["data"]["course"]
    assert outline["enrollment"]["resume_lesson_id"] == third.id


def test_path_enrollment_enrolls_courses(client, seeded):
    token = _student(client)
    response = client.post("/api/v1/learning/paths/cyber-foundations/enroll", headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["data"]["learning_path"]["progress"]["enrolled"] is True
    assert len(client.get("/api/v1/learning/enrollments", headers=bearer(token)).get_json()["data"]["courses"]) == 2
    paths = client.get("/api/v1/learning/paths", headers=bearer(token)).get_json()["data"]["learning_paths"]
    assert [p["slug"] for p in paths] == ["cyber-foundations"]


def test_student_cannot_see_another_students_progress(client, app, seeded):
    token = _student(client)
    client.post(f"/api/v1/learning/courses/{LINUX}/enroll", headers=bearer(token))
    client.post(f"/api/v1/learning/lessons/{_lessons(LINUX)[0].id}/complete", headers=bearer(token))
    make_user(email="b@example.com")
    other = app.test_client()
    other_token = login(other, email="b@example.com")
    assert other.get("/api/v1/learning/enrollments", headers=bearer(other_token)).get_json()["data"]["courses"] == []
    detail = other.get(f"/api/v1/catalog/courses/{LINUX}", headers=bearer(other_token)).get_json()["data"]["course"]
    assert detail["enrollment"] is None
