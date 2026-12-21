"""Health endpoints and the standard response envelope."""


def test_api_index_uses_envelope(client):
    payload = client.get("/api/v1").get_json()
    assert payload["success"] is True
    assert payload["data"]["name"] == "CyberArena API"
    assert payload["data"]["version"] == "v1"


def test_health_reports_database(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["status"] == "ok"
    assert data["database"]["connected"] is True


def test_database_health_ok(client):
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    assert response.get_json()["data"]["database"]["connected"] is True


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["success"] is False
    assert payload["error"]["code"] == "not_found"


def test_security_headers_present(client):
    response = client.get("/api/v1/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
