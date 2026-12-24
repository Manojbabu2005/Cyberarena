"""
FILE: tests/test_contact.py
PURPOSE: Contact form and admin inbox, public statistics and the notice about a lab that ran out of time (added in Phase 10).
"""
from datetime import timedelta

from app.extensions import db
from app.models import ContactMessage, LabSession, Notification
from app.utils.time import utcnow
from tests.conftest import bearer, login, make_user
from tests.lab_helpers import make_lab, start

INBOX = "/api/v1/admin/contact-messages"
FORM = {"name": " Asha ", "email": "asha@example.com", "subject": "bug", "message": "The page <b>is</b> broken."}


def test_message_reaches_the_admin_inbox(client):
    make_user("admin@example.com", ("admin",))
    make_user()
    r = client.post("/api/v1/contact", json=FORM)
    assert r.status_code == 201 and not r.get_json()["data"]
    admin = bearer(login(client, "admin@example.com"))
    data = client.get(INBOX, headers=admin).get_json()["data"]
    item = data["items"][0]
    assert data["new_count"] == 1 and (item["name"], item["subject_label"], item["status"]) == ("Asha", "Bug report", "new")
    assert item["message"] == FORM["message"]  # stored as typed; React escapes it
    # Only admins are told, and without personal data.
    notes = db.session.execute(db.select(Notification).filter_by(type="contact_message")).scalars().all()
    assert len(notes) == 1 and "asha" not in f"{notes[0].title}{notes[0].body}".lower()

    url = f"{INBOX}/{item['id']}"
    handled = client.patch(url, json={"status": "handled"}, headers=admin).get_json()["data"]["message"]
    assert handled["handled_by"] == "Test User" and handled["handled_at"]
    assert client.get(f"{INBOX}?status=new", headers=admin).get_json()["data"]["items"] == []
    assert client.patch(url, json={"status": "new"}, headers=admin).get_json()["data"]["message"]["handled_by"] is None
    assert client.delete(url, headers=admin).status_code == 200
    assert client.delete(url, headers=admin).status_code == 404
    assert db.session.query(ContactMessage).count() == 0


def test_contact_form_checks_its_input(client):
    for change in ({"name": " "}, {"email": "nope"}, {"subject": "other"}, {"message": "short"}, {"message": "x" * 4001}, {"status": "handled"}):
        assert client.post("/api/v1/contact", json={**FORM, **change}).status_code == 422, change
    assert db.session.query(ContactMessage).count() == 0


def test_only_admins_read_messages(client):
    make_user()
    make_user("teacher@example.com", ("instructor",))
    client.post("/api/v1/contact", json=FORM)
    assert client.get(INBOX).status_code == 401
    for email in ("student@example.com", "teacher@example.com"):
        assert client.get(INBOX, headers=bearer(login(client, email))).status_code == 403


def test_public_statistics_count_published_content_only(client, seeded):
    make_lab("hidden-lab", status="draft")
    stats = client.get("/api/v1/catalog/stats").get_json()["data"]["stats"]
    assert stats["courses"] == len(client.get("/api/v1/catalog/courses?per_page=50").get_json()["data"]["items"]) > 0
    assert stats["learning_paths"] == 1 and set(stats) == {"courses", "learning_paths", "labs", "challenges"}
    before = stats["labs"]
    make_lab("shown-lab")
    assert client.get("/api/v1/catalog/stats").get_json()["data"]["stats"]["labs"] == before + 1


def test_learner_is_told_when_a_lab_runs_out_of_time(client):
    make_user()
    make_lab()
    headers = bearer(login(client))
    session = start(client, headers)
    db.session.execute(db.update(LabSession).values(expires_at=utcnow() - timedelta(seconds=1)))
    db.session.commit()
    client.get(f"/api/v1/labs/sessions/{session['id']}", headers=headers)
    client.get(f"/api/v1/labs/sessions/{session['id']}", headers=headers)
    notes = [n for n in client.get("/api/v1/me/notifications", headers=headers).get_json()["data"]["items"] if n["type"] == "lab_expired"]
    assert len(notes) == 1 and "time limit" in notes[0]["body"]
