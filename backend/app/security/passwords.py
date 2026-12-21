"""
FILE: app/security/passwords.py

PURPOSE:
    Password hashing, verification and the password strength policy.

WHY IT EXISTS:
    Passwords are hashed with Werkzeug's ``generate_password_hash`` (scrypt,
    random salt per password). Keeping it in one module means the algorithm
    can be upgraded in one place.

KEY IDEA — timing-safe login:
    If an email does not exist we still run a hash check against
    ``DUMMY_HASH`` so "unknown email" and "wrong password" take roughly the
    same time. Otherwise attackers could discover registered emails by timing.

USED BY:
    services/auth_service.py, schemas/auth.py (policy), cli.py.
"""
import re

from werkzeug.security import check_password_hash, generate_password_hash

MIN_LENGTH = 8
MAX_LENGTH = 128

DUMMY_HASH = generate_password_hash("cyberarena-timing-equaliser")


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    if not password_hash:
        check_password_hash(DUMMY_HASH, password)
        return False
    return check_password_hash(password_hash, password)


def password_policy_errors(password: str, email: str | None = None) -> list[str]:
    """Return human-readable problems; an empty list means the password is acceptable."""
    errors = []
    if len(password) < MIN_LENGTH:
        errors.append(f"Password must be at least {MIN_LENGTH} characters.")
    if len(password) > MAX_LENGTH:
        errors.append(f"Password must be at most {MAX_LENGTH} characters.")
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors.append("Password must contain at least one letter and one number.")
    if email and password.lower() == email.lower():
        errors.append("Password must not be the same as your email.")
    return errors
