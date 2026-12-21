"""Login, access tokens, refresh rotation, reuse detection, logout, sessions."""
from datetime import timedelta

from app.extensions import db
from app.models import RefreshToken
from app.security.crypto import hash_token
from app.utils.time import utcnow
from tests.conftest import PASSWORD, bearer, csrf, login, make_user, refresh_cookie


def test_login_success_sets_cookies_and_returns_access_token(client):
    make_user()
    response = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": PASSWORD})
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["access_token"] and data["token_type"] == "Bearer"
    assert data["user"]["primary_role"] == "student"
    cookies = response.headers.getlist("Set-Cookie")
    refresh = next(c for c in cookies if c.startswith("ca_refresh="))
    assert "HttpOnly" in refresh and "SameSite=Strict" in refresh and "Path=/api/v1/auth" in refresh
    assert "Max-Age" not in refresh  # session cookie when remember=False
    assert response.headers["Cache-Control"] == "no-store"


def test_remember_me_sets_persistent_cookie(client):
    make_user()
    response = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": PASSWORD, "remember": True})
    refresh = next(c for c in response.headers.getlist("Set-Cookie") if c.startswith("ca_refresh="))
    assert "Max-Age=" in refresh


def test_refresh_token_stored_only_as_hash(client):
    make_user()
    login(client)
    raw = refresh_cookie(client).value
    record = db.session.execute(db.select(RefreshToken)).scalar_one()
    assert record.token_hash != raw and len(record.token_hash) == 64


def test_login_wrong_password_and_unknown_email_look_identical(client):
    make_user()
    wrong = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": "Wrong123456"})
    unknown = client.post("/api/v1/auth/login", json={"email": "ghost@example.com", "password": "Wrong123456"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.get_json() == unknown.get_json()


def test_inactive_user_cannot_login(client):
    make_user(active=False)
    response = client.post("/api/v1/auth/login", json={"email": "student@example.com", "password": PASSWORD})
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "account_inactive"


def test_me_requires_token(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "authentication_required"


def test_me_with_token(client):
    make_user()
    token = login(client)
    response = client.get("/api/v1/auth/me", headers=bearer(token))
    assert response.status_code == 200
    assert response.get_json()["data"]["user"]["email"] == "student@example.com"


def test_tampered_token_rejected(client):
    make_user()
    token = login(client)
    response = client.get("/api/v1/auth/me", headers=bearer(token[:-3] + "abc"))
    assert response.status_code == 401


def test_refresh_requires_csrf_header(client):
    make_user()
    login(client)
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "csrf_failed"


def test_refresh_rotates_token(client):
    make_user()
    login(client)
    first = refresh_cookie(client).value
    response = client.post("/api/v1/auth/refresh", headers=csrf(client))
    assert response.status_code == 200
    assert response.get_json()["data"]["access_token"]
    second = refresh_cookie(client).value
    assert first != second
    old = db.session.execute(db.select(RefreshToken).order_by(RefreshToken.id)).scalars().first()
    assert old.revoked_reason == "rotated" and old.replaced_by_id is not None


def test_refresh_reuse_revokes_whole_family(client, app):
    make_user()
    login(client)
    stolen = refresh_cookie(client).value
    assert client.post("/api/v1/auth/refresh", headers=csrf(client)).status_code == 200
    legit = refresh_cookie(client).value

    # Push the rotation outside the grace window, then replay the stolen token.
    old = db.session.execute(db.select(RefreshToken).order_by(RefreshToken.id)).scalars().first()
    old.revoked_at = utcnow() - timedelta(seconds=60)
    db.session.commit()

    attacker = app.test_client()
    attacker.set_cookie("ca_refresh", stolen, path="/api/v1/auth")
    attacker.set_cookie("ca_csrf", "x" * 20)
    replay = attacker.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "x" * 20})
    assert replay.status_code == 401

    # The legitimate user's newer token is now revoked too.
    victim = client.post("/api/v1/auth/refresh", headers=csrf(client))
    assert victim.status_code == 401
    assert refresh_cookie(client) is None or refresh_cookie(client).value != legit


def test_refresh_race_within_grace_window_does_not_revoke(client, app):
    make_user()
    login(client)
    first = refresh_cookie(client).value
    assert client.post("/api/v1/auth/refresh", headers=csrf(client)).status_code == 200

    other_tab = app.test_client()
    other_tab.set_cookie("ca_refresh", first, path="/api/v1/auth")
    other_tab.set_cookie("ca_csrf", "y" * 20)
    race = other_tab.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "y" * 20})
    assert race.status_code == 401 and race.get_json()["error"]["code"] == "refresh_race"
    assert client.post("/api/v1/auth/refresh", headers=csrf(client)).status_code == 200


def test_expired_refresh_token_rejected(client):
    make_user()
    login(client)
    record = db.session.execute(db.select(RefreshToken)).scalar_one()
    record.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    response = client.post("/api/v1/auth/refresh", headers=csrf(client))
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "refresh_token_expired"


def test_logout_revokes_refresh_token(client):
    make_user()
    login(client)
    raw = refresh_cookie(client).value
    headers = csrf(client)
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 200
    client.set_cookie("ca_refresh", raw, path="/api/v1/auth")
    client.set_cookie("ca_csrf", headers["X-CSRF-Token"])
    assert client.post("/api/v1/auth/refresh", headers=headers).status_code == 401


def test_sessions_list_and_revoke_other_device(client, app):
    make_user()
    login(client)
    laptop = app.test_client()
    login(laptop)
    token = login(client)  # second session on the same client replaces its cookie
    sessions = client.get("/api/v1/auth/sessions", headers=bearer(token)).get_json()["data"]["sessions"]
    assert len(sessions) == 3
    assert sum(s["current"] for s in sessions) == 1

    laptop_family = db.session.execute(
        db.select(RefreshToken.family_id).filter_by(token_hash=hash_token(refresh_cookie(laptop).value))
    ).scalar_one()
    assert client.delete(f"/api/v1/auth/sessions/{laptop_family}", headers=bearer(token)).status_code == 200
    assert laptop.post("/api/v1/auth/refresh", headers=csrf(laptop)).status_code == 401


def test_cannot_revoke_another_users_session(client, app):
    make_user()
    make_user(email="other@example.com")
    other = app.test_client()
    login(other, email="other@example.com")
    other_family = db.session.execute(db.select(RefreshToken.family_id)).scalars().first()
    token = login(client)
    response = client.delete(f"/api/v1/auth/sessions/{other_family}", headers=bearer(token))
    assert response.status_code == 404
    assert other.post("/api/v1/auth/refresh", headers=csrf(other)).status_code == 200
