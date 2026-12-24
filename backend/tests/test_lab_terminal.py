"""
FILE: tests/test_lab_terminal.py

PURPOSE:
    The terminal gateway over real WebSockets (a live server on a random
    localhost port, SQLite file or TEST_DATABASE_URL, fake runtime): tickets, origin, ownership
    and disconnection.
"""
import json
import os
import socket
import threading
import time
from datetime import timedelta

import pytest
from simple_websocket import Client, ConnectionClosed, ConnectionError as WsRefused
from werkzeug.serving import make_server

from app import create_app
from app.extensions import db
from app.labs.runtime import get_runtime
from app.models import LabTerminalTicket, User
from app.utils.time import utcnow
from tests.conftest import bearer, login, make_user
from tests.lab_helpers import API, make_lab, row, start

ORIGIN = "http://localhost:5173"


@pytest.fixture()
def live(tmp_path):
    app = create_app("testing", {
        "SQLALCHEMY_DATABASE_URI": os.getenv("TEST_DATABASE_URL") or f"sqlite:///{(tmp_path / 't.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "u"), "LAB_TERMINAL_CHECK_SECONDS": 0.2,
    })
    with app.app_context():
        db.create_all()
        server = make_server("127.0.0.1", 0, app, threaded=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        client = app.test_client()
        make_user()
        make_lab()
        headers = bearer(login(client))
        yield {"app": app, "client": client, "headers": headers, "session": start(client, headers),
               "url": f"ws://127.0.0.1:{server.server_port}{API}/terminal"}
        server.shutdown()
        db.session.remove()
        db.drop_all()
        db.engine.dispose()  # close the connections: PostgreSQL allows 100
        db.engine.dispose()


def ticket(live):
    r = live["client"].post(f"{API}/sessions/{live['session']['id']}/terminal-ticket", headers=live["headers"], json={})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["data"]["ticket"]


def connect(live, raw=None, origin=ORIGIN, first=None):
    ws = Client(live["url"], headers={"Origin": origin} if origin else {})
    ws.send(json.dumps(first or {"type": "auth", "ticket": raw, "cols": 100, "rows": 30}))
    return ws


def closed_reason(ws):
    """Read until the server says why it closed."""
    try:
        while True:
            data = ws.receive(timeout=5)
            assert data is not None, "server did not close the terminal"
            if isinstance(data, str) and json.loads(data)["type"] == "closed":
                return json.loads(data)["reason"]
    except ConnectionClosed:
        return "closed"


def opened(live):
    ws = connect(live, ticket(live))
    assert json.loads(ws.receive(timeout=5)) == {"type": "ready"}
    assert ws.receive(timeout=5) == b"fake$ "
    return ws


def test_terminal_round_trip(live):
    ws = opened(live)
    ws.send(json.dumps({"type": "input", "data": "ls é\r"}))
    assert ws.receive(timeout=5) == "ls é\r".encode()
    ws.send(json.dumps({"type": "resize", "cols": 9999, "rows": 1}))
    terminal = get_runtime().terminals[0]
    for _ in range(50):
        if terminal.size:
            break
        time.sleep(0.05)
    assert terminal.size == (300, 4)
    assert terminal.container_id == f"fake-{live['session']['id']}-workstation"  # chosen by the server
    ws.close()
    for _ in range(50):
        if terminal.closed:
            break
        time.sleep(0.05)
    assert terminal.closed


def test_tickets_are_single_use_hashed_and_expire(live):
    raw = ticket(live)
    assert db.session.query(LabTerminalTicket).filter_by(token_hash=raw).count() == 0
    ws = connect(live, raw)
    assert json.loads(ws.receive(timeout=5))["type"] == "ready"
    assert closed_reason(connect(live, raw)) == "unauthorized"
    old = ticket(live)
    for t in db.session.query(LabTerminalTicket):
        t.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    assert closed_reason(connect(live, old)) == "unauthorized"
    ws.close()


@pytest.mark.parametrize("first", [
    {"type": "input", "data": "id\r"}, {"type": "auth"}, {"type": "auth", "ticket": "x" * 43}, {"type": "auth", "ticket": ["a"]}, [1],
])
def test_no_valid_ticket_no_terminal(live, first):
    assert closed_reason(connect(live, first=first)) == "unauthorized"
    assert get_runtime().terminals == []


def test_nothing_follows_the_close_frame(live):
    """Regression: an HTTP response used to be written into the closed WebSocket."""
    host, port = live["url"].split("/")[2].split(":")
    with socket.create_connection((host, int(port)), timeout=5) as raw:
        raw.sendall((f"GET {API}/terminal HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                     "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        data = b""
        while chunk := raw.recv(4096):
            data += chunk
    assert data.startswith(b"HTTP/1.1 101") and b"forbidden" in data
    assert data.count(b"HTTP/1.1") == 1


def test_foreign_origin_is_refused(live):
    with pytest.raises(WsRefused, match="401"):  # refused during the handshake
        connect(live, ticket(live), origin="http://evil.example")
    assert closed_reason(connect(live, ticket(live), origin=None)) == "forbidden"
    assert get_runtime().terminals == []


@pytest.mark.parametrize("action,reason", [("stop", "student_stopped"), ("reset", "reset")])
def test_stop_and_reset_disconnect(live, action, reason):
    ws = opened(live)
    live["client"].post(f"{API}/sessions/{live['session']['id']}/{action}", headers=live["headers"], json={})
    assert closed_reason(ws) == reason
    assert get_runtime().terminals[0].closed


def test_expiry_and_account_changes_disconnect(live):
    ws = opened(live)
    record = row(live["session"]["id"])
    record.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    assert closed_reason(ws) == "session_ended"
    record.expires_at = utcnow() + timedelta(minutes=5)
    db.session.commit()
    pending = ticket(live)
    ws = opened(live)
    user = db.session.query(User).one()
    user.is_active = False
    db.session.commit()
    assert closed_reason(ws) == "session_ended"
    assert closed_reason(connect(live, pending)) == "unauthorized"


def test_terminal_count_is_limited(live):
    a, b = opened(live), opened(live)
    assert closed_reason(connect(live, ticket(live))) == "too_many_terminals"
    a.close(), b.close()
