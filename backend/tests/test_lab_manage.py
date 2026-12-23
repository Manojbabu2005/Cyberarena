"""
FILE: tests/test_lab_manage.py

PURPOSE:
    Lab management: RBAC, ownership, template allow-list, limits, write-only
    answers, review workflow, usage, admin stop, and the sample labs.
"""
import pytest

from app.extensions import db
from app.labs.templates import TEMPLATES
from app.models import Lab
from tests.conftest import bearer, login, make_user
from tests.lab_helpers import API, make_lab, row, start

M = "/api/v1/manage"
BODY = {
    "title": "My lab", "description": "d", "instructions": "i", "category": "dns", "template_key": "linux-files",
    "tasks": [{"title": "One", "answer": "s3cret-answer"}, {"title": "Two", "token_key": "hidden"}],
}


@pytest.fixture()
def staff(client):
    make_user("i1@example.com", roles=("instructor",), name="Ina")
    make_user("i2@example.com", roles=("instructor",))
    make_user("admin@example.com", roles=("admin",))
    make_user()
    return {k: bearer(login(client, f"{k}@example.com")) for k in ("i1", "i2", "admin", "student")}


def create(client, headers, **changes):
    return client.post(f"{M}/labs", headers=headers, json={**BODY, **changes})


def test_students_are_forbidden_and_instructors_isolated(client, staff):
    assert create(client, staff["student"]).status_code == 403
    created = create(client, staff["i1"])
    assert created.status_code == 201
    lab_id = created.get_json()["data"]["lab"]["id"]
    for method, path in [("GET", ""), ("PATCH", ""), ("DELETE", ""), ("POST", "/submit"), ("GET", "/sessions")]:
        assert client.open(f"{M}/labs/{lab_id}{path}", method=method, headers=staff["i2"], json={}).status_code == 404
    for path in (f"/labs/{lab_id}/review", f"/labs/{lab_id}/unpublish", "/lab-sessions/x/stop"):
        assert client.post(M + path, headers=staff["i1"], json={"decision": "approve"}).status_code == 403
    assert client.get(f"{M}/lab-sessions", headers=staff["i1"]).status_code == 403
    assert client.get(f"{M}/labs", headers=staff["i2"]).get_json()["data"]["labs"] == []


@pytest.mark.parametrize("changes", [
    {"template_key": "ubuntu:latest"}, {"image": "alpine"}, {"command": "sh"}, {"memory_mb": 4096}, {"cpu_millis": 8000},
    {"duration_minutes": 100000}, {"course_id": 999}, {"tasks": [{"title": "No answer"}]},
    {"tasks": [{"title": "Both", "answer": "x", "token_key": "hidden"}]}, {"tasks": [{"title": "Bad flag", "token_key": "root"}]},
])
def test_invalid_definitions_are_refused(client, staff, changes):
    assert create(client, staff["i1"], **changes).status_code == 422
    assert db.session.query(Lab).count() == 0


def test_answers_are_write_only_and_tasks_update_in_place(client, staff):
    response = create(client, staff["i1"])
    assert "s3cret-answer" not in response.get_data(as_text=True) and "scrypt" not in response.get_data(as_text=True)
    lab = response.get_json()["data"]["lab"]
    one, two = lab["tasks"]
    assert one["has_answer"] and two["token_key"] == "hidden"
    url = f"{M}/labs/{lab['id']}"
    updated = client.patch(url, headers=staff["i1"], json={"tasks": [{"id": two["id"], "title": "Two", "token_key": "locked"}, {"id": one["id"], "title": "One b"}]})
    tasks = updated.get_json()["data"]["lab"]["tasks"]
    assert [t["id"] for t in tasks] == [two["id"], one["id"]] and tasks[1]["has_answer"]
    # Changing the environment must not leave a flag that no longer exists.
    assert client.patch(url, headers=staff["i1"], json={"template_key": "ssh-logs"}).status_code == 422
    assert client.get(url, headers=staff["i1"]).get_json()["data"]["lab"]["template_key"] == "linux-files"
    other = create(client, staff["i2"], title="Other").get_json()["data"]["lab"]
    stolen = {"tasks": [{"id": one["id"], "title": "Stolen"}]}
    assert client.patch(f"{M}/labs/{other['id']}", headers=staff["i2"], json=stolen).status_code == 422


def test_slugs_never_collide_with_spa_pages(client, staff):
    lab = create(client, staff["i1"], title="Results").get_json()["data"]["lab"]
    assert lab["slug"] == "results-lab"


def test_review_workflow_and_locks(client, staff):
    lab_id = create(client, staff["i1"]).get_json()["data"]["lab"]["id"]
    url = f"{M}/labs/{lab_id}"
    assert client.post(f"{url}/submit", headers=staff["i1"], json={}).status_code == 200
    assert client.patch(url, headers=staff["i1"], json={"title": "Sneaky"}).status_code == 409
    assert client.post(f"{url}/review", headers=staff["admin"], json={"decision": "reject"}).status_code == 422
    assert client.post(f"{url}/review", headers=staff["admin"], json={"decision": "approve"}).get_json()["data"]["lab"]["status"] == "published"
    assert client.get(f"{API}/catalog/my-lab", headers=staff["student"]).status_code == 200
    assert client.delete(url, headers=staff["i1"]).status_code == 409
    detail = client.post(f"{url}/unpublish", headers=staff["admin"], json={"note": "fix"}).get_json()["data"]["lab"]
    assert detail["status"] == "draft" and [a["action"] for a in detail["approvals"]] == ["unpublished", "approved", "submitted"]
    assert client.get(f"{API}/catalog/my-lab", headers=staff["student"]).status_code == 404
    start(client, staff["i1"], "my-lab")  # authors may try their own draft


def test_usage_and_admin_stop(client, staff):
    lab = make_lab()
    session = start(client, staff["student"])
    active = client.get(f"{M}/lab-sessions", headers=staff["admin"]).get_json()["data"]["sessions"]
    assert [s["id"] for s in active] == [session["id"]] and active[0]["user"] == "Test User"
    assert client.post(f"{M}/lab-sessions/{session['id']}/stop", headers=staff["admin"], json={}).status_code == 200
    assert row(session["id"]).end_reason == "admin_stopped"
    card = client.get(f"{M}/labs/{lab.id}", headers=staff["admin"]).get_json()["data"]["lab"]
    assert card["usage"] == {"sessions": 1, "learners": 1, "completed": 0, "average_score": 0.0}


def test_sample_labs_are_valid_and_idempotent(app, staff):
    from app.models import User
    from app.seed.sample_labs import seed_labs

    teacher = db.session.execute(db.select(User).filter_by(email="i1@example.com")).scalar_one()
    assert len(seed_labs(teacher)) == 3
    db.session.commit()
    assert seed_labs(teacher) == []
    for lab in db.session.query(Lab):
        for task in lab.tasks:
            assert bool(task.answer_hash) != bool(task.token_key)
            assert task.token_key is None or task.token_key in TEMPLATES[lab.template_key].tokens
