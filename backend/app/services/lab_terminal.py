"""
FILE: app/services/lab_terminal.py

PURPOSE:
    The terminal gateway: connects one browser WebSocket to one shell in the
    student's own workstation container.

HOW A TERMINAL IS AUTHORISED:
    1. The SPA asks POST /labs/sessions/<id>/terminal-ticket with its normal
       access token. The session must be running and belong to the caller.
    2. It gets a random ticket: single use, valid 30 seconds, stored hashed.
    3. It opens the WebSocket and sends the ticket as the FIRST MESSAGE (never
       in the URL, where logs would keep it).
    4. redeem_ticket() uses it up atomically and checks everything again.
    The browser never names a container; the server looks it up.

WHILE CONNECTED:
    Every few seconds the gateway re-checks the session, its time limits and
    the account, so expiry, a password change or a deactivation disconnects
    the terminal. Stop/reset disconnect it immediately.

PROTOCOL:
    browser -> server  JSON: {type: auth, ticket, cols, rows} first, then
                       {type: input, data} | {type: resize, cols, rows}
    server -> browser  binary frames = terminal output
                       JSON: {type: ready} | {type: closed, reason}
"""
import json
import socket
import threading
import time
from collections import defaultdict
from datetime import timedelta

from flask import current_app
from simple_websocket import ConnectionClosed

from app.errors import ApiError
from app.extensions import db
from app.labs.runtime import LabRuntimeError, get_runtime
from app.models import LabSession, LabSessionStatus, LabTerminalTicket, User
from app.security.crypto import generate_token, hash_token
from app.services import lab_service
from app.utils.time import as_utc, utcnow

TICKET_TTL = timedelta(seconds=30)
AUTH_TIMEOUT = 10
MAX_TERMINALS = 2
MAX_INPUT = 16_384
ACTIVITY_WRITE_SECONDS = 30

_lock = threading.Lock()
_bridges: dict[str, set] = defaultdict(set)


# --------------------------------------------------------------------------- tickets
def issue_ticket(user, public_id: str) -> dict:
    session = lab_service.get_running(user, public_id)
    raw = generate_token()
    db.session.add(LabTerminalTicket(
        session_id=session.id, user_id=user.id, token_hash=hash_token(raw),
        token_version=user.token_version, expires_at=utcnow() + TICKET_TTL,
    ))
    db.session.commit()
    return {"ticket": raw, "expires_in": int(TICKET_TTL.total_seconds())}


def _authorised(session: LabSession | None, user: User | None, token_version: int) -> bool:
    return bool(
        session is not None and user is not None
        and session.user_id == user.id
        and session.status == LabSessionStatus.RUNNING
        and lab_service.is_overdue(session) is None
        and user.is_active and user.deleted_at is None
        and user.token_version == token_version
    )


def redeem_ticket(raw) -> tuple[LabSession, User] | None:
    if not isinstance(raw, str) or not 20 <= len(raw) <= 200:
        return None
    digest = hash_token(raw)
    used = db.session.execute(
        db.update(LabTerminalTicket)
        .where(LabTerminalTicket.token_hash == digest, LabTerminalTicket.used_at.is_(None))
        .values(used_at=utcnow()).execution_options(synchronize_session=False)
    )
    db.session.commit()
    if used.rowcount != 1:
        return None
    ticket = db.session.execute(db.select(LabTerminalTicket).filter_by(token_hash=digest)).scalar_one()
    if as_utc(ticket.expires_at) <= utcnow():
        return None
    session, user = db.session.get(LabSession, ticket.session_id), db.session.get(User, ticket.user_id)
    return (session, user) if _authorised(session, user, ticket.token_version) else None


# --------------------------------------------------------------------------- bridge
def _size(message: dict) -> tuple[int, int]:
    def number(key, default, low, high):
        value = message.get(key)
        return max(low, min(value, high)) if type(value) is int else default

    return number("cols", 80, 10, 300), number("rows", 24, 4, 120)


class Bridge:
    def __init__(self, ws, terminal, public_id: str):
        self.ws, self.terminal, self.public_id = ws, terminal, public_id
        self.reason = None
        self._once = threading.Lock()
        self._send = threading.Lock()  # output, 'ready' and 'closed' come from different threads

    def send(self, data) -> None:
        with self._send:
            self.ws.send(data)

    def close(self, reason: str) -> None:
        with self._once:
            if self.reason is not None:
                return
            self.reason = reason
        self.terminal.close()
        # A browser that stopped reading can block the output thread inside
        # send(); never let that hold up stopping a lab.
        got = self._send.acquire(timeout=2)
        try:
            if got:
                self.ws.send(json.dumps({"type": "closed", "reason": reason}))
                self.ws.close(1000)
            else:
                self.ws.sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass  # the browser has already gone
        finally:
            if got:
                self._send.release()

    def pump_output(self) -> None:
        try:
            while data := self.terminal.read():
                self.send(bytes(data))
        except Exception:
            pass
        self.close("shell_exited")


def close_session_terminals(public_id: str, reason: str) -> None:
    with _lock:
        bridges = list(_bridges.get(public_id, ()))
    for bridge in bridges:
        bridge.close(reason)


def _parse(raw) -> dict:
    if not isinstance(raw, str):
        return {}
    try:
        message = json.loads(raw)
    except ValueError:
        return {}
    return message if isinstance(message, dict) else {}


def _reject(ws, reason: str) -> None:
    ws.send(json.dumps({"type": "closed", "reason": reason}))
    ws.close(1008)


def serve(ws, origin: str | None) -> None:
    """Runs for the lifetime of one WebSocket."""
    try:
        _serve(ws, origin)
    finally:
        try:
            if ws.connected:
                ws.close()
            # Nothing may follow the close frame. Without this, the web server
            # would write a normal HTTP response into the WebSocket stream and
            # the browser would report "Invalid frame header".
            ws.sock.shutdown(socket.SHUT_WR)
        except Exception:
            pass  # already closed by the browser


def _serve(ws, origin: str | None) -> None:
    if origin not in current_app.config["CORS_ORIGINS"]:
        current_app.logger.warning("Lab terminal refused: origin %r", origin)
        return _reject(ws, "forbidden")
    first = _parse(ws.receive(timeout=AUTH_TIMEOUT))
    granted = redeem_ticket(first.get("ticket")) if first.get("type") == "auth" else None
    if granted is None:
        current_app.logger.warning("Lab terminal refused: invalid ticket")
        return _reject(ws, "unauthorized")

    session, user = granted
    session_id, public_id, user_id, version = session.id, session.public_id, user.id, user.token_version
    machine = next((m for m in session.machines if m.has_terminal), None)
    if machine is None:
        return _reject(ws, "unavailable")
    with _lock:
        full = len(_bridges.get(public_id, ())) >= MAX_TERMINALS
    if full:
        return _reject(ws, "too_many_terminals")
    try:
        terminal = get_runtime().open_terminal(machine.container_id, *_size(first))
    except LabRuntimeError as exc:
        current_app.logger.error("Lab terminal failed for session %s: %s", public_id, exc)
        return _reject(ws, "unavailable")

    bridge = Bridge(ws, terminal, public_id)
    with _lock:
        _bridges[public_id].add(bridge)
    try:
        lab_service.log_event(session, "terminal_opened")
        db.session.commit()
        bridge.send(json.dumps({"type": "ready"}))
        threading.Thread(target=bridge.pump_output, name="lab-terminal", daemon=True).start()
        _input_loop(ws, bridge, session_id, user_id, version)
    except ConnectionClosed:
        bridge.close("disconnected")
    finally:
        bridge.close("disconnected")
        with _lock:
            _bridges[public_id].discard(bridge)
            if not _bridges[public_id]:
                del _bridges[public_id]


def _input_loop(ws, bridge: Bridge, session_id: int, user_id: int, version: int) -> None:
    interval = current_app.config["LAB_TERMINAL_CHECK_SECONDS"]
    next_check, last_touch = 0.0, 0.0
    while bridge.reason is None:
        now = time.monotonic()
        if now >= next_check:
            next_check = now + interval
            db.session.remove()  # fresh data, and no connection held while waiting
            ok = _authorised(db.session.get(LabSession, session_id), db.session.get(User, user_id), version)
            db.session.remove()
            if not ok:
                return bridge.close("session_ended")
        raw = ws.receive(timeout=max(next_check - time.monotonic(), 0.05))
        if raw is None:
            continue
        message = _parse(raw)
        if message.get("type") == "resize":
            bridge.terminal.resize(*_size(message))
        elif message.get("type") == "input" and isinstance(message.get("data"), str):
            data = message["data"]
            if len(data) > MAX_INPUT:
                return bridge.close("message_too_large")
            try:
                bridge.terminal.write(data.encode("utf-8", "replace"))
            except Exception:  # the shell or container has gone
                return bridge.close("shell_exited")
            if time.monotonic() - last_touch > ACTIVITY_WRITE_SECONDS:
                last_touch = time.monotonic()
                lab_service.touch(session_id)
