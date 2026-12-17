def test_api_index_returns_foundation_metadata(client):
    response = client.get("/api/v1")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["name"] == "CyberArena API"
    assert payload["version"] == "v1"
    assert payload["phase"] == "foundation"


def test_health_endpoint_reports_ok_and_database_status(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["service"] == "cyberarena-api"
    assert payload["database"]["connected"] is True
    assert payload["database"]["status"] == "connected"


def test_database_health_endpoint_returns_200_when_connected(client):
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["database"]["connected"] is True


def test_unknown_route_returns_consistent_json_404(client):
    response = client.get("/api/v1/does-not-exist")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["error"]["status"] == 404
    assert payload["error"]["code"] == "not_found"
