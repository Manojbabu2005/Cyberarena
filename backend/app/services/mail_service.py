"""
FILE: app/services/mail_service.py

PURPOSE:
    Sends account e-mails (verification, password reset).

CURRENT STATE — READ THIS:
    No SMTP provider is configured yet, so real e-mail is NOT sent.
      * MAIL_BACKEND="console" (development): the message, including the
        link, is written to the backend log. Copy the link from the terminal.
      * MAIL_BACKEND="memory"  (tests): messages are appended to
        ``app.extensions["mail_outbox"]`` so tests can read the token.
    Adding SMTP later means adding a third backend here; callers do not change.

WHY LINKS USE "#token=":
    The token is placed in the URL *fragment*. Browsers never send the
    fragment to servers, so it does not end up in access logs or Referer headers.
"""
from flask import current_app


def _deliver(to: str, subject: str, body: str, meta: dict) -> None:
    backend = current_app.config.get("MAIL_BACKEND", "console")
    if backend == "memory":
        current_app.extensions.setdefault("mail_outbox", []).append(
            {"to": to, "subject": subject, "body": body, **meta}
        )
    elif backend == "console":
        current_app.logger.warning("[mail:console] To: %s | %s\n%s", to, subject, body)
    else:
        raise RuntimeError(f"Unsupported MAIL_BACKEND '{backend}'")


def send_verification_email(to: str, full_name: str, raw_token: str) -> None:
    link = f"{current_app.config['FRONTEND_URL']}/verify-email#token={raw_token}"
    body = (
        f"Hi {full_name},\n\nWelcome to CyberArena! Confirm your e-mail address:\n{link}\n\n"
        "This link expires in 24 hours. If you did not create an account, ignore this e-mail."
    )
    _deliver(to, "Verify your CyberArena account", body, {"kind": "verify_email", "token": raw_token})


def send_password_reset_email(to: str, full_name: str, raw_token: str) -> None:
    link = f"{current_app.config['FRONTEND_URL']}/reset-password#token={raw_token}"
    body = (
        f"Hi {full_name},\n\nA password reset was requested for your account:\n{link}\n\n"
        "This link expires in 30 minutes and can be used once. If this was not you, ignore this e-mail."
    )
    _deliver(to, "Reset your CyberArena password", body, {"kind": "password_reset", "token": raw_token})
