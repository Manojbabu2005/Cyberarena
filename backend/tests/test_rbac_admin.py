"""Role-based access control and admin user management."""
import pytest

from app.extensions import db
from app.models import AuditLog
from tests.conftest import bearer, login, make_user


@pytest.fixture()
def admin_token(client):
    make_user(email="admin@example.com", roles=("student", "admin"), name="Admin")
    return login(client, email="admin@example.com")


@pytest.mark.parametrize("role", ["student", "instructor"])
def test_non_admins_get_403_on_admin_routes(client, role):
    make_user(email=f"{role}@example.com", roles=(role,))
    token = login(client, email=f"{role}@example.com")
    for method, url in [("get", "/api/v1/admin/users"), ("put", "/api/v1/admin/users/1/roles"),
                        ("patch", "/api/v1/admin/users/1/status"), ("get", "/api/v1/admin/audit-logs")]:
        response = getattr(client, method)(url, json={}, headers=bearer(token))
        assert response.status_code == 403, url


def test_anonymous_gets_401_on_admin_routes(client):
    assert client.get("/api/v1/admin/users").status_code == 401


def test_admin_lists_and_searches_users(client, admin_token):
    make_user(email="alice@example.com", name="Alice Smith")
    make_user(email="bob@example.com", roles=("instructor",), name="Bob")
    data = client.get("/api/v1/admin/users", headers=bearer(admin_token)).get_json()["data"]
    assert data["pagination"]["total"] == 3
    found = client.get("/api/v1/admin/users?search=alice", headers=bearer(admin_token)).get_json()["data"]["items"]
    assert [u["email"] for u in found] == ["alice@example.com"]
    instr = client.get("/api/v1/admin/users?role=instructor", headers=bearer(admin_token)).get_json()["data"]["items"]
    assert [u["email"] for u in instr] == ["bob@example.com"]


def test_admin_promotes_user_and_old_token_is_invalidated(client, app, admin_token):
    user = make_user(email="alice@example.com")
    alice = app.test_client()
    alice_token = login(alice, email="alice@example.com")
    response = client.put(f"/api/v1/admin/users/{user.id}/roles", json={"roles": ["student", "instructor"]}, headers=bearer(admin_token))
    assert response.status_code == 200
    assert response.get_json()["data"]["user"]["primary_role"] == "instructor"
    # Old token carried the previous token_version -> rejected.
    assert alice.get("/api/v1/auth/me", headers=bearer(alice_token)).status_code == 401
    fresh = login(alice, email="alice@example.com")
    assert alice.get("/api/v1/auth/me", headers=bearer(fresh)).get_json()["data"]["user"]["roles"] == ["instructor", "student"]
    assert db.session.execute(db.select(AuditLog).filter_by(action="admin.roles_changed")).scalar_one()


def test_invalid_role_rejected(client, admin_token):
    user = make_user(email="alice@example.com")
    response = client.put(f"/api/v1/admin/users/{user.id}/roles", json={"roles": ["superuser"]}, headers=bearer(admin_token))
    assert response.status_code == 422


def test_admin_cannot_demote_self(client, admin_token):
    response = client.put("/api/v1/admin/users/1/roles", json={"roles": ["student"]}, headers=bearer(admin_token))
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "cannot_demote_self"


def test_last_admin_cannot_be_demoted_by_another_admin_scenario(client, app, admin_token):
    # Second admin demotes first admin: allowed while two admins exist.
    make_user(email="admin2@example.com", roles=("admin",))
    second = app.test_client()
    token2 = login(second, email="admin2@example.com")
    assert second.put("/api/v1/admin/users/1/roles", json={"roles": ["student"]}, headers=bearer(token2)).status_code == 200
    # Now admin2 is the last admin and cannot deactivate self.
    response = second.patch("/api/v1/admin/users/2/status", json={"is_active": False}, headers=bearer(token2))
    assert response.status_code == 400


def test_deactivation_blocks_login_and_existing_tokens(client, app, admin_token):
    user = make_user(email="alice@example.com")
    alice = app.test_client()
    alice_token = login(alice, email="alice@example.com")
    response = client.patch(f"/api/v1/admin/users/{user.id}/status", json={"is_active": False}, headers=bearer(admin_token))
    assert response.status_code == 200
    assert alice.get("/api/v1/auth/me", headers=bearer(alice_token)).status_code == 401
    from tests.conftest import csrf
    assert alice.post("/api/v1/auth/refresh", headers=csrf(alice)).status_code == 401
    # Reactivate
    assert client.patch(f"/api/v1/admin/users/{user.id}/status", json={"is_active": True}, headers=bearer(admin_token)).status_code == 200
    login(alice, email="alice@example.com")


def test_user_detail_includes_history(client, admin_token):
    user = make_user(email="alice@example.com")
    client.patch(f"/api/v1/admin/users/{user.id}/status", json={"is_active": False}, headers=bearer(admin_token))
    data = client.get(f"/api/v1/admin/users/{user.id}", headers=bearer(admin_token)).get_json()["data"]
    assert data["user"]["is_active"] is False
    assert any(h["action"] == "admin.user_deactivated" for h in data["history"])


def test_missing_user_404(client, admin_token):
    assert client.get("/api/v1/admin/users/999", headers=bearer(admin_token)).status_code == 404


def test_audit_logs_listing(client, admin_token):
    data = client.get("/api/v1/admin/audit-logs?action=auth.login", headers=bearer(admin_token)).get_json()["data"]
    assert data["pagination"]["total"] >= 1
