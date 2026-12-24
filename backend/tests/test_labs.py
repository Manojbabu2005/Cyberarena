"""
FILE: tests/test_labs.py

PURPOSE:
    Student lab API with the fake runtime: access rules, session ownership,
    lifecycle, answers, limits, failures and the sweeper.
"""
import json
import logging
from datetime import timedelta

import pytest

from app.extensions import db
from app.labs.runtime import LabRuntimeError, get_runtime
from app.models import (
    AuditLog, ContentStatus, Course, Enrollment, LabSession, LabTaskAttempt, LabTerminalTicket, PointsTransaction,
)
from app.services import lab_maintenance, lab_service
from app.utils.time import utcnow
from tests.conftest import bearer, login, make_user
from tests.lab_helpers import API, make_lab, row, start

LOG = logging.getLogger("test")


@pytest.fixture()
def student(client):
    make_user()
    return bearer(login(client))


def error(response):
    return response.status_code, response.get_json()["error"]["code"]


def test_every_lab_endpoint_requires_login(app, client):
    public = {"/api/v1/labs/terminal"}  # WebSocket: authenticated by ticket instead
    checked = 0
    for rule in app.url_map.iter_rules():
        if not (rule.rule.startswith("/api/v1/labs") or "/manage/lab" in rule.rule) or rule.rule in public:
            continue
        url = rule.rule.replace("<int:lab_id>", "1").replace("<int:task_id>", "1").replace("<public_id>", "x").replace("<slug>", "x")
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            assert client.open(url, method=method, json={}).status_code == 401, (method, url)
            checked += 1
    assert checked >= 20


def test_catalog_hides_drafts_and_never_leaks_answers(client, student):
    make_lab()
    make_lab("draft-lab", status=ContentStatus.DRAFT.value)
    labs = client.get(f"{API}/catalog", headers=student).get_json()["data"]["labs"]
    assert [lab["slug"] for lab in labs] == ["demo-lab"]
    assert labs[0]["my_status"] == "not_started" and labs[0]["points"] == 40
    assert error(client.get(f"{API}/catalog/draft-lab", headers=student)) == (404, "not_found")
    assert error(client.post(f"{API}/catalog/draft-lab/start", headers=student, json={})) == (404, "not_found")
    session = start(client, student)
    text = client.get(f"{API}/catalog/demo-lab", headers=student).get_data(as_text=True) + json.dumps(session)
    for secret in ("answer_hash", "scrypt", "token_key", "look closely", "container_id", "fake-", "CA{"):
        assert secret not in text


def test_course_labs_need_enrolment(client, student):
    course = Course(slug="c", title="Course C", status=ContentStatus.PUBLISHED.value)
    db.session.add(course)
    db.session.commit()
    make_lab(course=course)
    assert client.get(f"{API}/catalog/demo-lab", headers=student).get_json()["data"]["lab"]["access"]["allowed"] is False
    assert error(client.post(f"{API}/catalog/demo-lab/start", headers=student, json={})) == (403, "enrollment_required")
    assert get_runtime().calls == []
    user_id = db.session.execute(db.text("select id from users")).scalar_one()
    db.session.add(Enrollment(user_id=user_id, course_id=course.id))
    db.session.commit()
    start(client, student)


def test_other_users_get_404_for_every_session_route(client, student):
    lab = make_lab()
    session = start(client, student)
    make_user("other@example.com")
    make_user("admin@example.com", roles=("admin",))
    task = lab.tasks[0].id
    base = f"{API}/sessions/{session['id']}"
    for email in ("other@example.com", "admin@example.com"):
        headers = bearer(login(client, email))
        for method, url, body in [
            ("GET", base, None), ("GET", f"{base}/network", None), ("POST", f"{base}/stop", {}), ("POST", f"{base}/reset", {}),
            ("POST", f"{base}/terminal-ticket", {}), ("POST", f"{base}/tasks/{task}/answer", {"answer": "forty two"}),
            ("POST", f"{base}/tasks/{task}/hint", {}),
        ]:
            assert error(client.open(url, method=method, headers=headers, json=body)) == (404, "not_found"), url
        assert client.get(f"{API}/sessions", headers=headers).get_json()["data"]["sessions"] == []
    assert row(session["id"]).status == "running"
    assert db.session.query(LabTaskAttempt).count() == db.session.query(LabTerminalTicket).count() == 0


def test_client_cannot_choose_what_runs(client, student):
    make_lab()
    for body in ({"image": "alpine"}, {"command": "sh"}, {"memory_mb": 9999}, {"user_id": 1}):
        assert client.post(f"{API}/catalog/demo-lab/start", headers=student, json=body).status_code == 422
    assert get_runtime().calls == []


def test_limits_are_clamped_even_if_the_row_is_wrong(client, student):
    make_lab(duration_minutes=9999, cpu_millis=99999, memory_mb=99999)
    start(client, student)
    _, _, limits, lifetime, _ = get_runtime().calls[0]
    assert limits == {"duration_minutes": 120, "cpu_millis": 1000, "memory_mb": 256}
    assert lifetime <= 120 * 60 + 60


def test_one_active_session_per_user_and_platform_cap(app, client, student):
    make_lab()
    make_lab("second-lab")
    session = start(client, student)
    assert error(client.post(f"{API}/catalog/second-lab/start", headers=student, json={})) == (409, "session_active")
    # The database refuses a second active row even if the check is bypassed.
    first = row(session["id"])
    db.session.add(LabSession(user_id=first.user_id, lab_id=first.lab_id, active_key=first.active_key, expires_at=utcnow()))
    with pytest.raises(Exception, match="(?i)unique"):
        db.session.commit()
    db.session.rollback()

    app.config["LAB_MAX_CONCURRENT_SESSIONS"] = 1
    make_user("b@example.com")
    b = bearer(login(client, "b@example.com"))
    assert error(client.post(f"{API}/catalog/demo-lab/start", headers=b, json={})) == (503, "labs_busy")
    client.post(f"{API}/sessions/{session['id']}/stop", headers=student, json={})
    start(client, b)


def test_answers_points_hint_and_completion(client, student):
    lab = make_lab()
    fixed, token = [t.id for t in lab.tasks]
    session = start(client, student)
    base = f"{API}/sessions/{session['id']}"

    def answer(task, text):
        return client.post(f"{base}/tasks/{task}/answer", headers=student, json={"answer": text}).get_json()["data"]["result"]

    assert answer(fixed, "41")["correct"] is False
    hint = client.post(f"{base}/tasks/{fixed}/hint", headers=student, json={}).get_json()["data"]["hint"]
    assert hint == "look closely"
    result = answer(fixed, "  forty   TWO ")
    assert result["correct"] and result["points_awarded"] == 10
    assert answer(fixed, "forty two")["already_solved"] is True
    flag = get_runtime().calls[0][4]["hidden"]
    assert flag.startswith("CA{") and answer(token, flag)["points_awarded"] == 30

    detail = client.get(base, headers=student).get_json()["data"]["session"]
    assert detail["score_percent"] == 100 and detail["tasks"][0]["hint"] == "look closely"
    ended = client.post(f"{base}/stop", headers=student, json={}).get_json()["data"]["session"]
    assert ended["status"] == "completed" and ended["tasks_completed"] == 2
    assert get_runtime().sessions == {}
    assert error(client.post(f"{base}/tasks/{fixed}/answer", headers=student, json={"answer": "x"})) == (409, "session_not_running")

    # A second session has a different flag and never pays twice.
    second = start(client, student)
    base = f"{API}/sessions/{second['id']}"
    assert answer(token, flag)["correct"] is False
    assert answer(fixed, "forty two")["points_awarded"] == 0
    assert db.session.query(PointsTransaction).count() == 2
    dash = client.get("/api/v1/me/dashboard", headers=student).get_json()["data"]["dashboard"]
    assert dash["labs"]["completed"] == 1 and dash["labs"]["active_session"]["id"] == second["id"]
    assert any(e["type"] == "lab_completed" for e in dash["recent_activity"])


def test_staff_do_not_earn_points(client):
    lab = make_lab()
    make_user("t@example.com", roles=("student", "instructor"))
    headers = bearer(login(client, "t@example.com"))
    session = start(client, headers)
    r = client.post(f"{API}/sessions/{session['id']}/tasks/{lab.tasks[0].id}/answer", headers=headers, json={"answer": "forty two"})
    assert r.get_json()["data"]["result"] == {"correct": True, "already_solved": False, "points_awarded": 0, "message": "Correct!", "new_achievements": []}


def test_reset_keeps_time_and_progress_and_stop_is_idempotent(client, student):
    lab = make_lab()
    session = start(client, student)
    base = f"{API}/sessions/{session['id']}"
    client.post(f"{base}/tasks/{lab.tasks[0].id}/answer", headers=student, json={"answer": "forty two"})
    after = client.post(f"{base}/reset", headers=student, json={}).get_json()["data"]["session"]
    assert after["status"] == "running" and after["reset_count"] == 1
    assert after["expires_at"] == session["expires_at"] and after["tasks"][0]["solved"] is True
    assert [c[0] for c in get_runtime().calls] == ["provision", "destroy", "provision"]
    assert len(row(session["id"]).machines) == 1
    for _ in range(2):
        assert client.post(f"{base}/stop", headers=student, json={}).status_code == 200
    assert row(session["id"]).status == "stopped"


@pytest.mark.parametrize("field,reason", [("expires_at", "time_limit"), ("last_activity_at", "idle_limit")])
def test_overdue_sessions_end_on_access_and_by_sweep(client, student, field, reason):
    make_lab()
    for by_sweep in (False, True):
        session = start(client, student)
        record = row(session["id"])
        setattr(record, field, utcnow() - timedelta(hours=1))
        db.session.commit()
        if by_sweep:
            assert lab_maintenance.sweep(LOG)["expired"] == 1
        else:
            assert error(client.post(f"{API}/sessions/{session['id']}/terminal-ticket", headers=student, json={})) == (409, "session_not_running")
        record = row(session["id"])
        assert (record.status, record.end_reason, record.active_key) == ("expired", reason, None)
        assert get_runtime().sessions == {}


def test_start_failure_is_cleaned_up_and_sanitised(client, student):
    make_lab()
    get_runtime().fail_next = True
    response = client.post(f"{API}/catalog/demo-lab/start", headers=student, json={})
    assert error(response) == (503, "lab_unavailable") and "secret host detail" not in response.get_data(as_text=True)
    record = db.session.query(LabSession).one()
    assert record.status == "failed" and record.active_key is None and get_runtime().sessions == {}
    start(client, student)


def test_failed_cleanup_is_retried(client, student, monkeypatch):
    make_lab()
    session = start(client, student)
    runtime = get_runtime()

    def broken(_sid):
        raise LabRuntimeError("docker down")

    with monkeypatch.context() as patch:
        patch.setattr(runtime, "destroy", broken)
        body = client.post(f"{API}/sessions/{session['id']}/stop", headers=student, json={}).get_json()["data"]["session"]
        assert body["status"] == "stopping"  # never reported as ended while containers remain
        assert error(client.post(f"{API}/catalog/demo-lab/start", headers=student, json={})) == (409, "session_active")
    row(session["id"]).status_changed_at = utcnow() - timedelta(minutes=2)
    db.session.commit()
    assert lab_maintenance.sweep(LOG)["recovered"] == 1
    assert row(session["id"]).status == "stopped" and runtime.sessions == {}


def test_sweeper_handles_stuck_dead_and_orphaned(client, student):
    make_lab()
    runtime = get_runtime()
    session = start(client, student)
    runtime.sessions["orphan"] = True
    assert lab_maintenance.sweep(LOG) == {"expired": 0, "recovered": 0, "failed": 0, "orphans": 1}
    assert session["id"] in runtime.sessions and row(session["id"]).status == "running"
    runtime.sessions[session["id"]] = False  # container died
    assert lab_maintenance.sweep(LOG)["failed"] == 1
    assert row(session["id"]).status == "failed"
    stuck = row(start(client, student)["id"])
    stuck.status, stuck.status_changed_at = "provisioning", utcnow() - timedelta(minutes=10)
    db.session.commit()
    assert lab_maintenance.sweep(LOG)["recovered"] == 1
    assert row(stuck.public_id).status == "failed"


def test_transition_has_exactly_one_winner(client, student):
    make_lab()
    record = row(start(client, student)["id"])
    assert lab_service._transition(record, ("running",), "stopping") is True
    assert lab_service._transition(record, ("running",), "resetting") is False
    assert row(record.public_id).status == "stopping"


def test_network_view_and_audit(client, student):
    make_lab(template="recon-pair")
    session = start(client, student)
    network = client.get(f"{API}/sessions/{session['id']}/network", headers=student).get_json()["data"]["network"]
    assert {m["name"] for m in network["machines"]} == {"workstation", "web01"}
    assert network["links"] == [{"from": "workstation", "to": "web01"}] and network["internet_access"] is False
    client.post(f"{API}/sessions/{session['id']}/stop", headers=student, json={})
    actions = {a.action for a in db.session.query(AuditLog)}
    assert {"lab.session_started", "lab.session_ended"} <= actions


def test_fake_runtime_is_refused_outside_tests(app):
    app.extensions.pop("lab_runtime", None)
    app.config["TESTING"] = False
    with pytest.raises(RuntimeError):
        get_runtime()
    app.config["TESTING"] = True
