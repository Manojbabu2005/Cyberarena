"""My Profile: editing, privacy flags, learning stats and avatar uploads."""
import os

from tests.conftest import bearer, login, make_user

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP = b"RIFF\x24\x00\x00\x00WEBPVP8 " + b"\x00" * 32


def _token(client):
    make_user()
    return login(client)


def _upload(client, token, data, name="me.png", content_type="image/png"):
    from io import BytesIO

    return client.put(
        "/api/v1/me/profile/avatar",
        data={"avatar": (BytesIO(data), name, content_type)},
        headers=bearer(token),
        content_type="multipart/form-data",
    )


def test_profile_defaults_are_private(client):
    token = _token(client)
    profile = client.get("/api/v1/me/profile", headers=bearer(token)).get_json()["data"]["profile"]
    assert profile["is_public"] is False and profile["show_on_leaderboard"] is True
    assert profile["bio"] == "" and profile["skills"] == [] and profile["avatar_url"] is None
    assert profile["stats"]["enrolled_courses"] == 0 and profile["completed_courses"] == []


def test_update_profile_cleans_skills(client):
    token = _token(client)
    response = client.patch(
        "/api/v1/me/profile",
        json={"full_name": "  Sam   Student ", "bio": "I like blue team work.", "skills": ["Linux", " linux ", "Wireshark  basics"], "is_public": True},
        headers=bearer(token),
    )
    assert response.status_code == 200
    profile = response.get_json()["data"]["profile"]
    assert profile["user"]["full_name"] == "Sam Student"
    assert profile["skills"] == ["Linux", "Wireshark basics"]
    assert profile["is_public"] is True


def test_profile_cannot_change_email_or_roles(client):
    token = _token(client)
    for body in ({"email": "evil@example.com"}, {"roles": ["admin"]}):
        assert client.patch("/api/v1/me/profile", json=body, headers=bearer(token)).status_code == 422
    me = client.get("/api/v1/auth/me", headers=bearer(token)).get_json()["data"]["user"]
    assert me["roles"] == ["student"]


def test_profile_limits(client):
    token = _token(client)
    assert client.patch("/api/v1/me/profile", json={"bio": "x" * 1001}, headers=bearer(token)).status_code == 422
    assert client.patch("/api/v1/me/profile", json={"skills": [str(i) for i in range(21)]}, headers=bearer(token)).status_code == 422
    assert client.patch("/api/v1/me/profile", json={"full_name": "x"}, headers=bearer(token)).status_code == 422


def test_avatar_upload_and_serving(client, app):
    token = _token(client)
    response = _upload(client, token, PNG)
    assert response.status_code == 200, response.get_json()
    url = response.get_json()["data"]["profile"]["avatar_url"]
    assert url.startswith("/api/v1/media/avatars/") and url.endswith(".png")
    image = client.get(url)
    assert image.status_code == 200 and image.mimetype == "image/png"
    assert image.headers["X-Content-Type-Options"] == "nosniff"
    assert image.data == PNG
    # /auth/me exposes it for the header avatar
    assert client.get("/api/v1/auth/me", headers=bearer(token)).get_json()["data"]["user"]["avatar_url"] == url


def test_avatar_types_detected_by_content_not_name(client):
    token = _token(client)
    assert _upload(client, token, JPEG, "photo.png").get_json()["data"]["profile"]["avatar_url"].endswith(".jpg")
    assert _upload(client, token, WEBP, "x.webp", "image/webp").status_code == 200
    # Pretending to be a PNG does not work
    assert _upload(client, token, b"<html><script>alert(1)</script>", "x.png").status_code == 422
    svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    assert _upload(client, token, svg, "x.svg", "image/svg+xml").status_code == 422
    assert client.put("/api/v1/me/profile/avatar", headers=bearer(token)).status_code == 422


def test_avatar_size_limit(client):
    token = _token(client)
    big = PNG + b"\x00" * (512 * 1024)
    assert _upload(client, token, big).status_code == 413


def test_replacing_and_removing_avatar_deletes_files(client, app):
    token = _token(client)
    folder = os.path.join(app.config["UPLOAD_FOLDER"], "avatars")
    _upload(client, token, PNG)
    _upload(client, token, JPEG, "b.jpg", "image/jpeg")
    assert len(os.listdir(folder)) == 1
    response = client.delete("/api/v1/me/profile/avatar", headers=bearer(token))
    assert response.get_json()["data"]["profile"]["avatar_url"] is None
    assert os.listdir(folder) == []


def test_media_route_rejects_unknown_and_traversal_names(client):
    assert client.get("/api/v1/media/avatars/abc.png").status_code == 404
    assert client.get("/api/v1/media/avatars/..%2F..%2Fconfig.py").status_code == 404
    assert client.get(f"/api/v1/media/avatars/{'a' * 32}.png").status_code == 404  # valid name, no file


def test_profile_requires_login(client):
    assert client.get("/api/v1/me/profile").status_code == 401
    assert client.patch("/api/v1/me/profile", json={"bio": "x"}).status_code == 401
