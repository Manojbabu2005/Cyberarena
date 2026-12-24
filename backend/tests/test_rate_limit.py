"""Authentication endpoints are rate limited (429 after the limit)."""
from app import create_app
from app.extensions import db


def test_login_rate_limited():
    app = create_app("testing", {"RATELIMIT_ENABLED": True})
    with app.app_context():
        db.create_all()
        client = app.test_client()
        codes = [
            client.post("/api/v1/auth/login", json={"email": "x@example.com", "password": "Wrong12345"}).status_code
            for _ in range(11)
        ]
        assert codes[:10] == [401] * 10
        assert codes[10] == 429
        assert client.post("/api/v1/auth/login", json={}).get_json()["success"] is False
        db.drop_all()
        db.engine.dispose()  # close the connections: PostgreSQL allows 100
