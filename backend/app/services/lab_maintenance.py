"""
FILE: app/services/lab_maintenance.py

PURPOSE:
    Automatic cleanup. sweep() runs every LAB_SWEEP_SECONDS in development
    (started by run.py) or through `flask --app run labs-sweep --loop`:

      1. end sessions past their time or idle limit
      2. finish sessions stuck in a transitional state (crash, Docker error)
      3. fail running sessions whose containers have died
      4. remove containers that belong to no active session

    One failing session never prevents the others from being cleaned.
"""
import threading
from datetime import timedelta

from app.extensions import db
from app.labs.runtime import LabRuntimeError, get_runtime
from app.models import LabSession, LabSessionStatus as S, LabTerminalTicket
from app.services import lab_service
from app.utils.time import as_utc, utcnow

STALE = timedelta(seconds=180)


def _sessions(*statuses) -> list[LabSession]:
    return list(db.session.execute(db.select(LabSession).where(LabSession.status.in_(statuses))).scalars())


def sweep(logger) -> dict:
    counts = {"expired": 0, "recovered": 0, "failed": 0, "orphans": 0}

    def guarded(key, action):
        try:
            if action():
                counts[key] += 1
        except Exception:
            db.session.rollback()
            logger.exception("Lab sweep step failed (%s)", key)

    for session in _sessions(S.RUNNING):
        reason = lab_service.is_overdue(session)
        if reason:
            guarded("expired", lambda s=session, r=reason: lab_service.end_session(s, r))

    now = utcnow()
    for session in _sessions(S.STOPPING, S.PROVISIONING, S.RESETTING):
        if session.status == S.STOPPING:
            # Give a normal stop a moment before helping it along.
            if as_utc(session.status_changed_at) + timedelta(seconds=30) <= now:
                guarded("recovered", lambda s=session: lab_service.finish_stopping(s))
        elif as_utc(session.status_changed_at) + STALE <= now:
            reason = "start_failed" if session.status == S.PROVISIONING else "reset_failed"
            guarded("recovered", lambda s=session, r=reason: lab_service.end_session(s, r, (s.status,)))

    # Order matters: running rows first, then containers, then active rows.
    # A session that starts in between is then never mistaken for a dead one
    # or an orphan, and end_session() ignores a session reset meanwhile.
    running = [(s, s.public_id, s.reset_count) for s in _sessions(S.RUNNING)]
    try:
        live = get_runtime().live_sessions()
    except LabRuntimeError as exc:
        logger.warning("Lab sweep: runtime not reachable: %s", exc)
        return counts
    for session, public_id, resets in running:
        if not live.get(public_id) and session.reset_count == resets:
            guarded("failed", lambda s=session: lab_service.end_session(s, "machine_failed"))
    db.session.commit()  # end the read transaction so new rows are visible
    active = set(db.session.execute(db.select(LabSession.public_id).where(LabSession.status.in_(S.ACTIVE))).scalars())
    for public_id in set(live) - active:
        guarded("orphans", lambda p=public_id: (get_runtime().destroy(p), True)[1])

    db.session.execute(db.delete(LabTerminalTicket).where(LabTerminalTicket.expires_at < now - timedelta(hours=1)))
    db.session.commit()
    return counts


def run_loop(app, stop: threading.Event | None = None) -> None:
    stop = stop or threading.Event()
    while not stop.wait(app.config["LAB_SWEEP_SECONDS"]):
        with app.app_context():
            try:
                counts = sweep(app.logger)
                if any(counts.values()):
                    app.logger.info("Lab sweep: %s", counts)
            except Exception:
                app.logger.exception("Lab sweep failed")


def start_background_sweeper(app) -> None:
    if app.config["LAB_RUNTIME"] != "disabled":
        threading.Thread(target=run_loop, args=(app,), name="lab-sweeper", daemon=True).start()
