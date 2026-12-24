"""Phase 7 additions to authoring: order, uploads, categories, options, history."""
import io
import os

from tests.test_authoring import QUIZ, _build_course, tokens  # noqa: F401 (fixture)

API = "/api/v1/manage"
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32


def tree(client, headers, cid):
    return client.get(f"{API}/courses/{cid}", headers=headers).get_json()["data"]["course"]


def upload(client, headers, lesson_id, data, name="notes.txt", title=""):
    return client.post(f"{API}/lessons/{lesson_id}/files", headers=headers, data={"file": (io.BytesIO(data), name), "title": title},
                       content_type="multipart/form-data")


def test_reorder_modules_and_move_lessons(client, tokens):  # noqa: F811
    ivy = tokens["ivy"]
    cid, first = _build_course(client, ivy)
    client.put(f"{API}/lessons/{first}/quiz", json=QUIZ, headers=ivy)
    m2 = client.post(f"{API}/courses/{cid}/modules", json={"title": "Second"}, headers=ivy).get_json()["data"]["course"]["modules"][1]["id"]
    second = client.post(f"{API}/modules/{m2}/lessons", json={"title": "Later"}, headers=ivy).get_json()["data"]["lesson_id"]
    m1 = tree(client, ivy, cid)["modules"][0]["id"]
    url = f"{API}/courses/{cid}/structure"
    r = client.put(url, json={"modules": [{"id": m2, "lesson_ids": [first, second]}, {"id": m1, "lesson_ids": []}]}, headers=ivy)
    modules = r.get_json()["data"]["course"]["modules"]
    assert [(m["id"], [l["id"] for l in m["lessons"]]) for m in modules] == [(m2, [first, second]), (m1, [])]
    assert modules[0]["lessons"][0]["quiz"]["questions"]  # moving keeps the quiz
    # incomplete, duplicated or foreign ids change nothing
    for bad in ([{"id": m1, "lesson_ids": [first, second]}], [{"id": m1, "lesson_ids": [first]}, {"id": m2, "lesson_ids": []}],
                [{"id": m1, "lesson_ids": [first, first]}, {"id": m2, "lesson_ids": [second]}], [{"id": m1, "lesson_ids": [first, second, 999]}, {"id": m2, "lesson_ids": []}]):
        assert client.put(url, json={"modules": bad}, headers=ivy).status_code == 409
    good = [{"id": m1, "lesson_ids": []}, {"id": m2, "lesson_ids": [first, second]}]
    assert client.put(url, json={"modules": good}, headers=tokens["ian"]).status_code == 404
    client.post(f"{API}/courses/{cid}/submit", json={}, headers=ivy)
    assert client.put(url, json={"modules": good}, headers=ivy).get_json()["error"]["code"] == "content_locked"


def test_upload_and_serve(client, app, tokens):  # noqa: F811
    ivy = tokens["ivy"]
    cid, lesson = _build_course(client, ivy)
    image = upload(client, ivy, lesson, PNG, "../../evil.html", "Diagram").get_json()["data"]["resource"]
    assert image["resource_type"] == "image" and image["title"] == "Diagram" and image["url"].endswith(".png") and "evil" not in image["url"]
    text = upload(client, ivy, lesson, "Grüße\n".encode(), "folder/notes.txt").get_json()["data"]["resource"]
    assert text["resource_type"] == "download" and text["title"] == "notes.txt"
    shown, download = client.get(image["url"]), client.get(text["url"])
    assert shown.mimetype == "image/png" and "attachment" not in shown.headers.get("Content-Disposition", "")
    assert "attachment" in download.headers["Content-Disposition"] and download.headers["X-Content-Type-Options"] == "nosniff"
    shown.close(), download.close()
    folder = os.path.join(app.config["UPLOAD_FOLDER"], "content")
    assert len(os.listdir(folder)) == 2
    client.delete(f"{API}/resources/{image['id']}", headers=ivy)
    assert client.get(image["url"]).status_code == 404
    client.delete(f"{API}/lessons/{lesson}", headers=ivy)
    assert os.listdir(folder) == []


def test_upload_rules(client, app, tokens):  # noqa: F811
    cid, lesson = _build_course(client, tokens["ivy"])
    for data, name in ((b"MZ\x90\x00\x03binary\xff", "image.png"), (b"PK\x03\x04\xff\xfe\x00", "a.zip"), (b"", "a.txt"), (b"a\x00b", "a.txt")):
        assert upload(client, tokens["ivy"], lesson, data, name).status_code == 422, name
    # HTML is only text here: stored as .txt and downloaded, never shown as a page
    page = upload(client, tokens["ivy"], lesson, b"<script>alert(1)</script>", "x.html").get_json()["data"]["resource"]
    r = client.get(page["url"])
    assert page["url"].endswith(".txt") and r.mimetype == "text/plain" and "attachment" in r.headers["Content-Disposition"]
    r.close()
    assert upload(client, tokens["ian"], lesson, PNG).status_code == 404
    assert upload(client, tokens["student"], lesson, PNG).status_code == 403
    big = PNG + b"\0" * (app.config["CONTENT_FILE_MAX_BYTES"] - len(PNG))
    assert upload(client, tokens["ivy"], lesson, big).status_code == 201  # above the usual 1 MB request limit
    assert upload(client, tokens["ivy"], lesson, big + b"\0").status_code == 413
    assert client.get("/api/v1/media/content/..%2f..%2fapp.py").status_code == 404
    client.post(f"{API}/courses/{cid}/submit", json={}, headers=tokens["ivy"])
    assert upload(client, tokens["ivy"], lesson, PNG).status_code == 409


def test_categories_options_and_history(client, tokens):  # noqa: F811
    admin, ivy = tokens["admin"], tokens["ivy"]
    make = lambda name: client.post(f"{API}/categories", json={"name": name}, headers=admin).get_json()["data"]["category"]  # noqa: E731
    used, free = make("Forensics"), make("Malware")
    cid, _ = _build_course(client, ivy)
    client.patch(f"{API}/courses/{cid}", json={"category_id": used["id"]}, headers=ivy)
    assert client.patch(f"{API}/categories/{free['id']}", json={"name": "forensics"}, headers=admin).status_code == 409
    assert client.patch(f"{API}/categories/{used['id']}", json={"name": "Digital forensics"}, headers=admin).get_json()["data"]["category"]["slug"] == "forensics"
    assert client.delete(f"{API}/categories/{used['id']}", headers=admin).get_json()["error"]["code"] == "category_in_use"
    assert client.delete(f"{API}/categories/{free['id']}", headers=ivy).status_code == 403
    assert client.delete(f"{API}/categories/{free['id']}", headers=admin).status_code == 200
    options = client.get(f"{API}/courses/options", headers=ivy).get_json()["data"]
    assert [c["name"] for c in options["categories"]] == ["Digital forensics"] and options["instructors"] == []
    staff = client.get(f"{API}/courses/options", headers=admin).get_json()["data"]["instructors"]
    assert {i["full_name"] for i in staff} == {"Ivy", "Ian", "Ada"}
    client.post(f"{API}/courses/{cid}/submit", json={"note": "ready"}, headers=ivy)
    notes = client.get("/api/v1/me/notifications", headers=admin).get_json()["data"]["items"]
    assert notes[0]["link"] == f"/app/admin/courses?edit={cid}"
    client.post(f"{API}/courses/{cid}/review", json={"decision": "approve"}, headers=admin)
    assert [(a["action"], a["actor"]) for a in tree(client, ivy, cid)["approvals"]] == [("approved", "Ada"), ("submitted", "Ivy")]
