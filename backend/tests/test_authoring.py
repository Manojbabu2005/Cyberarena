"""Instructor/admin authoring, ownership, publication workflow, quiz validation."""
import pytest

from app.extensions import db
from app.models import ContentApproval
from tests.conftest import bearer, get_course, login, make_user

QUIZ = {
    "title": "Check",
    "pass_percentage": 50,
    "questions": [
        {"prompt": "2 + 2 = 4", "question_type": "true_false", "explanation": "Arithmetic.",
         "options": [{"text": "True", "is_correct": True}, {"text": "False", "is_correct": False}]},
    ],
}


@pytest.fixture()
def tokens(client, app):
    make_user(email="ivy@example.com", roles=("instructor",), name="Ivy")
    make_user(email="ian@example.com", roles=("instructor",), name="Ian")
    make_user(email="admin@example.com", roles=("admin",), name="Ada")
    make_user(email="student@example.com")
    result = {}
    for name in ("ivy", "ian", "admin", "student"):
        c = app.test_client()
        result[name] = bearer(login(c, email=f"{name}@example.com"))
    return result


def _build_course(client, headers, title="Packet Analysis 101"):
    course = client.post("/api/v1/manage/courses", json={"title": title, "summary": "s", "difficulty": "beginner"}, headers=headers)
    assert course.status_code == 201, course.get_json()
    cid = course.get_json()["data"]["course"]["id"]
    module = client.post(f"/api/v1/manage/courses/{cid}/modules", json={"title": "Basics"}, headers=headers).get_json()["data"]["course"]["modules"][0]
    lesson = client.post(f"/api/v1/manage/modules/{module['id']}/lessons",
                         json={"title": "Intro", "content": "# Hello", "video_url": "https://youtu.be/dQw4w9WgXcQ"}, headers=headers)
    assert lesson.status_code == 201, lesson.get_json()
    return cid, lesson.get_json()["data"]["lesson_id"]


def test_students_cannot_use_authoring_api(client, tokens):
    assert client.get("/api/v1/manage/courses", headers=tokens["student"]).status_code == 403
    assert client.post("/api/v1/manage/courses", json={"title": "Nope nope"}, headers=tokens["student"]).status_code == 403


def test_instructor_creates_course_as_draft_with_unique_slug(client, tokens):
    cid, _ = _build_course(client, tokens["ivy"])
    _build_course(client, tokens["ivy"])  # same title
    courses = client.get("/api/v1/manage/courses", headers=tokens["ivy"]).get_json()["data"]["courses"]
    assert {c["slug"] for c in courses} == {"packet-analysis-101", "packet-analysis-101-2"}
    assert all(c["status"] == "draft" for c in courses)
    # Draft is not public
    assert client.get("/api/v1/catalog/courses/packet-analysis-101").status_code == 404


def test_video_embed_is_derived_and_unsupported_hosts_rejected(client, tokens):
    cid, lesson_id = _build_course(client, tokens["ivy"])
    tree = client.get(f"/api/v1/manage/courses/{cid}", headers=tokens["ivy"]).get_json()["data"]["course"]
    assert tree["modules"][0]["lessons"][0]["video_embed_url"] == "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ"
    bad = client.patch(f"/api/v1/manage/lessons/{lesson_id}", json={"video_url": "https://evil.example/embed"}, headers=tokens["ivy"])
    assert bad.status_code == 422
    js = client.post(f"/api/v1/manage/lessons/{lesson_id}/resources", json={"title": "x", "url": "javascript:alert(1)"}, headers=tokens["ivy"])
    assert js.status_code == 422


def test_instructor_cannot_see_or_edit_another_instructors_course(client, tokens):
    cid, lesson_id = _build_course(client, tokens["ivy"])
    assert client.get(f"/api/v1/manage/courses/{cid}", headers=tokens["ian"]).status_code == 404
    assert client.patch(f"/api/v1/manage/courses/{cid}", json={"title": "Hijacked"}, headers=tokens["ian"]).status_code == 404
    assert client.patch(f"/api/v1/manage/lessons/{lesson_id}", json={"title": "Hijacked"}, headers=tokens["ian"]).status_code == 404
    assert client.get("/api/v1/manage/courses", headers=tokens["ian"]).get_json()["data"]["courses"] == []


def test_instructor_cannot_reassign_or_self_publish(client, tokens):
    cid, _ = _build_course(client, tokens["ivy"])
    assert client.patch(f"/api/v1/manage/courses/{cid}", json={"instructor_id": 2}, headers=tokens["ivy"]).status_code == 403
    assert client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "approve"}, headers=tokens["ivy"]).status_code == 403


def test_full_review_workflow(client, tokens):
    cid, _ = _build_course(client, tokens["ivy"])
    submitted = client.post(f"/api/v1/manage/courses/{cid}/submit", json={"note": "ready"}, headers=tokens["ivy"])
    assert submitted.get_json()["data"]["course"]["status"] == "pending_review"
    # Locked for the instructor while pending
    locked = client.patch(f"/api/v1/manage/courses/{cid}", json={"summary": "changed"}, headers=tokens["ivy"])
    assert locked.status_code == 409 and locked.get_json()["error"]["code"] == "content_locked"
    # Reject requires a note
    assert client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "reject"}, headers=tokens["admin"]).status_code == 422
    rejected = client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "reject", "note": "Add a quiz"}, headers=tokens["admin"])
    assert rejected.get_json()["data"]["course"]["status"] == "rejected"
    # Editable again, resubmit, approve
    assert client.patch(f"/api/v1/manage/courses/{cid}", json={"summary": "better"}, headers=tokens["ivy"]).status_code == 200
    client.post(f"/api/v1/manage/courses/{cid}/submit", json={}, headers=tokens["ivy"])
    approved = client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "approve"}, headers=tokens["admin"])
    assert approved.get_json()["data"]["course"]["status"] == "published"
    assert client.get("/api/v1/catalog/courses/packet-analysis-101").status_code == 200
    history = client.get(f"/api/v1/manage/courses/{cid}/approvals", headers=tokens["ivy"]).get_json()["data"]["approvals"]
    assert [h["action"] for h in history] == ["approved", "submitted", "rejected", "submitted"]
    # Unpublish
    client.post(f"/api/v1/manage/courses/{cid}/unpublish", json={}, headers=tokens["admin"])
    assert client.get("/api/v1/catalog/courses/packet-analysis-101").status_code == 404


def test_empty_course_cannot_be_submitted(client, tokens):
    cid = client.post("/api/v1/manage/courses", json={"title": "Empty course"}, headers=tokens["ivy"]).get_json()["data"]["course"]["id"]
    response = client.post(f"/api/v1/manage/courses/{cid}/submit", json={}, headers=tokens["ivy"])
    assert response.status_code == 409 and response.get_json()["error"]["code"] == "course_incomplete"


def test_quiz_validation_rules(client, tokens):
    _, lesson_id = _build_course(client, tokens["ivy"])
    url = f"/api/v1/manage/lessons/{lesson_id}/quiz"
    two_correct = {**QUIZ, "questions": [{**QUIZ["questions"][0], "options": [{"text": "True", "is_correct": True}, {"text": "False", "is_correct": True}]}]}
    assert client.put(url, json=two_correct, headers=tokens["ivy"]).status_code == 422
    none_correct = {**QUIZ, "questions": [{"prompt": "Pick", "question_type": "multiple", "options": [{"text": "a", "is_correct": False}, {"text": "b", "is_correct": False}]}]}
    assert client.put(url, json=none_correct, headers=tokens["ivy"]).status_code == 422
    saved = client.put(url, json=QUIZ, headers=tokens["ivy"])
    assert saved.status_code == 200
    assert saved.get_json()["data"]["quiz"]["questions"][0]["options"][0]["is_correct"] is True  # author view has answers


def test_quiz_with_attempts_cannot_be_replaced(client, app, tokens):
    cid, lesson_id = _build_course(client, tokens["ivy"])
    client.put(f"/api/v1/manage/lessons/{lesson_id}/quiz", json=QUIZ, headers=tokens["ivy"])
    client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "approve"}, headers=tokens["admin"])
    client.post("/api/v1/learning/courses/packet-analysis-101/enroll", headers=tokens["student"])
    quiz = get_course("packet-analysis-101").modules[0].lessons[0].quiz
    client.post(f"/api/v1/learning/quizzes/{quiz.id}/attempts", json={"answers": {}}, headers=tokens["student"])
    response = client.put(f"/api/v1/manage/lessons/{lesson_id}/quiz", json=QUIZ, headers=tokens["admin"])
    assert response.status_code == 409


def test_archive_is_soft_delete(client, tokens):
    cid, _ = _build_course(client, tokens["ivy"])
    assert client.delete(f"/api/v1/manage/courses/{cid}", headers=tokens["ivy"]).status_code == 200
    assert client.get(f"/api/v1/manage/courses/{cid}", headers=tokens["ivy"]).status_code == 404
    from app.models import Course

    assert db.session.get(Course, cid).deleted_at is not None


def test_admin_manages_learning_paths(client, tokens):
    cid, _ = _build_course(client, tokens["ivy"])
    assert client.post("/api/v1/manage/learning-paths", json={"title": "Blue Team"}, headers=tokens["ivy"]).status_code == 403
    path = client.post("/api/v1/manage/learning-paths", json={"title": "Blue Team", "summary": "s"}, headers=tokens["admin"]).get_json()["data"]["learning_path"]
    client.put(f"/api/v1/manage/learning-paths/{path['id']}/courses", json={"course_ids": [cid]}, headers=tokens["admin"])
    # Course is still a draft -> path cannot be published
    assert client.post(f"/api/v1/manage/learning-paths/{path['id']}/status", json={"publish": True}, headers=tokens["admin"]).status_code == 409
    client.post(f"/api/v1/manage/courses/{cid}/review", json={"decision": "approve"}, headers=tokens["admin"])
    assert client.post(f"/api/v1/manage/learning-paths/{path['id']}/status", json={"publish": True}, headers=tokens["admin"]).status_code == 200
    public = client.get("/api/v1/catalog/learning-paths/blue-team").get_json()["data"]["learning_path"]
    assert [c["id"] for c in public["courses"]] == [cid]
    assert db.session.execute(db.select(ContentApproval).filter_by(content_type="learning_path")).scalar_one()


def test_categories_admin_only(client, tokens):
    assert client.post("/api/v1/manage/categories", json={"name": "Forensics"}, headers=tokens["ivy"]).status_code == 403
    assert client.post("/api/v1/manage/categories", json={"name": "Forensics"}, headers=tokens["admin"]).status_code == 201
    assert client.post("/api/v1/manage/categories", json={"name": "Forensics"}, headers=tokens["admin"]).status_code == 409
    assert client.get("/api/v1/catalog/categories").get_json()["data"]["categories"][0]["slug"] == "forensics"
