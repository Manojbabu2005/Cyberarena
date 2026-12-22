"""Challenge management: permissions, write-only flags, review workflow, hints, stats."""
from app.extensions import db
from app.models import AuditLog, Challenge, Notification, PointsTransaction
from tests.conftest import bearer, login, make_user

FLAG = "CA{test_flag_123}"
NEW = {
    "title": "Port detective",
    "summary": "Find the open port.",
    "description": "Which port does SSH use by default? Submit `CA{...}`.",
    "category": "networking",
    "difficulty": "beginner",
    "points": 100,
    "flag": FLAG,
    "hints": [{"content": "Think of the SSH RFC.", "cost": 10}],
}


def staff(client):
    make_user(email="ivy@example.com", roles=("instructor",), name="Ivy")
    make_user(email="otto@example.com", roles=("instructor",), name="Otto")
    make_user(email="admin@example.com", roles=("admin",), name="Ada")
    return login(client, "ivy@example.com"), login(client, "otto@example.com"), login(client, "admin@example.com")


def create(client, token, **overrides):
    response = client.post("/api/v1/manage/challenges", json={**NEW, **overrides}, headers=bearer(token))
    assert response.status_code == 201, response.get_json()
    return response.get_json()["data"]["challenge"]


def test_create_returns_no_flag_material(client):
    ivy, _, _ = staff(client)
    response = client.post("/api/v1/manage/challenges", json=NEW, headers=bearer(ivy))
    body = response.get_data(as_text=True)
    challenge = response.get_json()["data"]["challenge"]
    assert challenge["status"] == "draft" and challenge["has_flag"] is True
    assert FLAG not in body and "scrypt:" not in body and "flag_hash" not in body
    assert challenge["hints"][0]["cost"] == 10
    stored = db.session.get(Challenge, challenge["id"])
    assert stored.flag_hash.startswith("scrypt:") and FLAG not in stored.flag_hash
    audit = db.session.execute(db.select(AuditLog).filter_by(action="ctf.challenge_created")).scalar_one()
    assert FLAG not in str(audit.details)


def test_role_and_ownership_rules(client):
    ivy, otto, admin = staff(client)
    challenge = create(client, ivy)
    make_user()
    student = login(client)
    assert client.get("/api/v1/manage/challenges", headers=bearer(student)).status_code == 403
    assert client.post("/api/v1/manage/challenges", json=NEW, headers=bearer(student)).status_code == 403
    assert client.get(f"/api/v1/manage/challenges/{challenge['id']}", headers=bearer(otto)).status_code == 404
    assert client.patch(f"/api/v1/manage/challenges/{challenge['id']}", json={"points": 500}, headers=bearer(otto)).status_code == 404
    assert client.get("/api/v1/manage/challenges", headers=bearer(otto)).get_json()["data"]["challenges"] == []
    assert len(client.get("/api/v1/manage/challenges", headers=bearer(admin)).get_json()["data"]["challenges"]) == 1
    # instructors cannot review their own work
    assert client.post(f"/api/v1/manage/challenges/{challenge['id']}/review", json={"decision": "approve"}, headers=bearer(ivy)).status_code == 403


def test_review_workflow(client):
    ivy, _, admin = staff(client)
    make_user()
    student = login(client)
    cid = create(client, ivy, flag=None)["id"]
    url = f"/api/v1/manage/challenges/{cid}"

    assert client.post(f"{url}/submit", json={}, headers=bearer(ivy)).status_code == 409  # no flag yet
    client.patch(url, json={"flag": FLAG}, headers=bearer(ivy))
    assert client.post(f"{url}/submit", json={"note": "ready"}, headers=bearer(ivy)).get_json()["data"]["challenge"]["status"] == "pending_review"
    assert db.session.execute(db.select(Notification).filter(Notification.title.like("Challenge submitted%"))).scalar_one()
    assert client.patch(url, json={"points": 300}, headers=bearer(ivy)).status_code == 409  # locked while in review
    assert client.get("/api/v1/ctf/challenges/port-detective", headers=bearer(student)).status_code == 404

    assert client.post(f"{url}/review", json={"decision": "reject"}, headers=bearer(admin)).status_code == 422  # note required
    approved = client.post(f"{url}/review", json={"decision": "approve", "note": "Nice"}, headers=bearer(admin))
    assert approved.get_json()["data"]["challenge"]["status"] == "published"
    assert client.get("/api/v1/ctf/challenges/port-detective", headers=bearer(student)).status_code == 200
    titles = [n.title for n in db.session.execute(db.select(Notification)).scalars()]
    assert "Challenge approved and published: Port detective" in titles

    history = client.get(url, headers=bearer(ivy)).get_json()["data"]["challenge"]["approvals"]
    assert [h["action"] for h in history] == ["approved", "submitted"]

    client.post(f"{url}/unpublish", json={"note": "fixing"}, headers=bearer(admin))
    assert client.get("/api/v1/ctf/challenges/port-detective", headers=bearer(student)).status_code == 404


def test_flag_edits(client):
    ivy, _, _ = staff(client)
    cid = create(client, ivy)["id"]
    url = f"/api/v1/manage/challenges/{cid}"
    before = db.session.get(Challenge, cid).flag_hash
    client.patch(url, json={"summary": "changed"}, headers=bearer(ivy))
    db.session.expire_all()
    assert db.session.get(Challenge, cid).flag_hash == before  # omitted flag keeps the hash
    response = client.patch(url, json={"flag_case_sensitive": False}, headers=bearer(ivy))
    assert response.status_code == 422 and "flag" in response.get_json()["error"]["details"]
    client.patch(url, json={"flag": "CA{New}", "flag_case_sensitive": False}, headers=bearer(ivy))
    db.session.expire_all()
    assert db.session.get(Challenge, cid).flag_hash != before
    assert client.patch(url, json={"flag": "abc"}, headers=bearer(ivy)).status_code == 422  # too short
    assert client.patch(url, json={"category": "astrology"}, headers=bearer(ivy)).status_code == 422


def test_points_change_does_not_rewrite_history(client):
    ivy, _, admin = staff(client)
    cid = create(client, ivy)["id"]
    client.post(f"/api/v1/manage/challenges/{cid}/review", json={"decision": "approve"}, headers=bearer(admin))
    make_user()
    student = login(client)
    client.post("/api/v1/ctf/challenges/port-detective/submit", json={"flag": "CA{22}"}, headers=bearer(student))
    client.post("/api/v1/ctf/challenges/port-detective/submit", json={"flag": FLAG}, headers=bearer(student))
    client.patch(f"/api/v1/manage/challenges/{cid}", json={"points": 500}, headers=bearer(admin))
    assert [t.amount for t in db.session.execute(db.select(PointsTransaction)).scalars()] == [100]

    detail = client.get(f"/api/v1/manage/challenges/{cid}", headers=bearer(ivy)).get_json()["data"]["challenge"]
    assert detail["stats"] == {"attempts": 2, "participants": 1, "solves": 1, "success_rate": 100.0}
    subs = client.get(f"/api/v1/manage/challenges/{cid}/submissions", headers=bearer(ivy)).get_json()["data"]["submissions"]
    assert [(s["correct"], s["submitted"]) for s in subs] == [(True, None), (False, "CA{22}")]


def test_hint_management_and_archive(client):
    ivy, otto, _ = staff(client)
    cid = create(client, ivy)["id"]
    added = client.post(f"/api/v1/manage/challenges/{cid}/hints", json={"content": "Port 2x", "cost": 30}, headers=bearer(ivy))
    hints = added.get_json()["data"]["challenge"]["hints"]
    assert [h["cost"] for h in hints] == [10, 30]
    assert client.patch(f"/api/v1/manage/challenge-hints/{hints[1]['id']}", json={"cost": 5}, headers=bearer(otto)).status_code == 404
    updated = client.patch(f"/api/v1/manage/challenge-hints/{hints[1]['id']}", json={"cost": 5}, headers=bearer(ivy))
    assert updated.get_json()["data"]["challenge"]["hints"][1]["cost"] == 5
    left = client.delete(f"/api/v1/manage/challenge-hints/{hints[0]['id']}", headers=bearer(ivy)).get_json()["data"]["challenge"]["hints"]
    assert [(h["position"], h["content"]) for h in left] == [(1, "Port 2x")]
    assert client.delete(f"/api/v1/manage/challenges/{cid}", headers=bearer(ivy)).status_code == 200
    assert client.get(f"/api/v1/manage/challenges/{cid}", headers=bearer(ivy)).status_code == 404
