"""Registration and e-mail verification."""
from app.extensions import db
from app.models import EmailVerificationToken, User
from app.utils.time import utcnow
from datetime import timedelta

from tests.conftest import PASSWORD, outbox

REG = {"full_name": "Asha Rao", "email": "Asha@Example.com", "password": PASSWORD, "confirm_password": PASSWORD}


def test_register_creates_unverified_student_and_sends_mail(client, app):
    response = client.post("/api/v1/auth/register", json=REG)
    assert response.status_code == 201
    user = response.get_json()["data"]["user"]
    assert user["email"] == "asha@example.com"  # normalised
    assert user["roles"] == ["student"]
    assert user["email_verified"] is False
    assert "password" not in str(response.get_json())
    mails = outbox(app)
    assert len(mails) == 1 and mails[0]["kind"] == "verify_email"
    assert "#token=" in mails[0]["body"]


def test_password_is_hashed_not_stored_plain(client, app):
    client.post("/api/v1/auth/register", json=REG)
    stored = db.session.execute(db.select(User)).scalar_one()
    assert stored.password_hash != PASSWORD
    assert stored.password_hash.startswith("scrypt:")


def test_register_rejects_role_field(client):
    response = client.post("/api/v1/auth/register", json={**REG, "role": "admin"})
    assert response.status_code == 422
    assert "role" in response.get_json()["error"]["details"]
    assert db.session.execute(db.select(User)).first() is None


def test_register_duplicate_email(client):
    client.post("/api/v1/auth/register", json=REG)
    response = client.post("/api/v1/auth/register", json={**REG, "email": "asha@example.com"})
    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "email_taken"


def test_register_validation_errors(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"full_name": "A", "email": "not-an-email", "password": "short", "confirm_password": "other"},
    )
    assert response.status_code == 422
    details = response.get_json()["error"]["details"]
    assert {"full_name", "email", "confirm_password"} <= set(details)


def test_register_weak_password(client):
    response = client.post(
        "/api/v1/auth/register",
        json={**REG, "password": "alllettersonly", "confirm_password": "alllettersonly"},
    )
    assert response.status_code == 422
    assert "password" in response.get_json()["error"]["details"]


def test_unverified_user_cannot_login(client):
    client.post("/api/v1/auth/register", json=REG)
    response = client.post("/api/v1/auth/login", json={"email": REG["email"], "password": PASSWORD})
    assert response.status_code == 403
    assert response.get_json()["error"]["code"] == "email_not_verified"


def test_verify_email_then_login(client, app):
    client.post("/api/v1/auth/register", json=REG)
    token = outbox(app)[0]["token"]
    response = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.get_json()["data"]["user"]["email_verified"] is True
    assert client.post("/api/v1/auth/login", json={"email": REG["email"], "password": PASSWORD}).status_code == 200


def test_verification_token_is_single_use(client, app):
    client.post("/api/v1/auth/register", json=REG)
    token = outbox(app)[0]["token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    again = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert again.status_code == 400
    assert again.get_json()["error"]["code"] == "invalid_or_expired_token"


def test_expired_verification_token_rejected(client, app):
    client.post("/api/v1/auth/register", json=REG)
    token = outbox(app)[0]["token"]
    record = db.session.execute(db.select(EmailVerificationToken)).scalar_one()
    record.expires_at = utcnow() - timedelta(minutes=1)
    db.session.commit()
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 400


def test_raw_verification_token_not_stored(client, app):
    client.post("/api/v1/auth/register", json=REG)
    token = outbox(app)[0]["token"]
    record = db.session.execute(db.select(EmailVerificationToken)).scalar_one()
    assert record.token_hash != token and len(record.token_hash) == 64


def test_resend_verification_invalidates_old_token(client, app):
    client.post("/api/v1/auth/register", json=REG)
    old = outbox(app)[0]["token"]
    response = client.post("/api/v1/auth/resend-verification", json={"email": REG["email"]})
    assert response.status_code == 200
    new = outbox(app)[1]["token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": old}).status_code == 400
    assert client.post("/api/v1/auth/verify-email", json={"token": new}).status_code == 200


def test_resend_verification_is_generic_for_unknown_email(client, app):
    response = client.post("/api/v1/auth/resend-verification", json={"email": "nobody@example.com"})
    assert response.status_code == 200
    assert outbox(app) == []
