"""Forgot / reset / change password."""
from datetime import timedelta

from app.extensions import db
from app.models import PasswordResetToken
from app.utils.time import utcnow
from tests.conftest import PASSWORD, bearer, csrf, login, make_user, outbox

NEW = "N3wPassword99"


def _request_reset(client, app):
    response = client.post("/api/v1/auth/forgot-password", json={"email": "student@example.com"})
    assert response.status_code == 200
    return outbox(app)[-1]["token"]


def test_forgot_password_is_generic(client, app):
    make_user()
    known = client.post("/api/v1/auth/forgot-password", json={"email": "student@example.com"})
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "ghost@example.com"})
    assert known.get_json() == unknown.get_json()
    assert len(outbox(app)) == 1


def test_reset_password_flow_logs_out_everywhere(client, app):
    make_user()
    old_access = login(client)
    token = _request_reset(client, app)
    response = client.post("/api/v1/auth/reset-password", json={"token": token, "password": NEW, "confirm_password": NEW})
    assert response.status_code == 200
    # Old access token is dead immediately (token_version bumped).
    assert client.get("/api/v1/auth/me", headers=bearer(old_access)).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": PASSWORD}).status_code == 401
    assert client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": NEW}).status_code == 200


def test_reset_token_single_use(client, app):
    make_user()
    token = _request_reset(client, app)
    body = {"token": token, "password": NEW, "confirm_password": NEW}
    assert client.post("/api/v1/auth/reset-password", json=body).status_code == 200
    assert client.post("/api/v1/auth/reset-password", json=body).status_code == 400


def test_reset_token_expires(client, app):
    make_user()
    token = _request_reset(client, app)
    record = db.session.execute(db.select(PasswordResetToken)).scalar_one()
    record.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    body = {"token": token, "password": NEW, "confirm_password": NEW}
    assert client.post("/api/v1/auth/reset-password", json=body).status_code == 400


def test_new_reset_request_invalidates_previous_token(client, app):
    make_user()
    first = _request_reset(client, app)
    second = _request_reset(client, app)
    assert client.post("/api/v1/auth/reset-password", json={"token": first, "password": NEW, "confirm_password": NEW}).status_code == 400
    assert client.post("/api/v1/auth/reset-password", json={"token": second, "password": NEW, "confirm_password": NEW}).status_code == 200


def test_reset_enforces_password_policy(client, app):
    make_user()
    token = _request_reset(client, app)
    response = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "weak", "confirm_password": "weak"})
    assert response.status_code == 422


def test_change_password_keeps_current_device_and_logs_out_others(client, app):
    make_user()
    other = app.test_client()
    login(other)
    token = login(client)
    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": NEW, "confirm_password": NEW},
        headers=bearer(token),
    )
    assert response.status_code == 200
    new_token = response.get_json()["data"]["access_token"]
    assert client.get("/api/v1/auth/me", headers=bearer(new_token)).status_code == 200
    assert client.get("/api/v1/auth/me", headers=bearer(token)).status_code == 401
    assert client.post("/api/v1/auth/refresh", headers=csrf(client)).status_code == 200
    assert other.post("/api/v1/auth/refresh", headers=csrf(other)).status_code == 401


def test_change_password_requires_current_password(client):
    make_user()
    token = login(client)
    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": "Wrong12345", "new_password": NEW, "confirm_password": NEW},
        headers=bearer(token),
    )
    assert response.status_code == 400
