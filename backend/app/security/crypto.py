"""
FILE: app/security/crypto.py

PURPOSE:
    Generate unguessable random tokens and hash them for storage.

WHY SHA-256 AND NOT scrypt HERE:
    Passwords are low-entropy, so they need a slow hash. These tokens are
    256-bit random values — brute force is impossible anyway — so a fast hash
    is fine and lets us look a token up by its hash with a unique index.

USED BY:
    services/token_service.py, services/auth_service.py.
"""
import hashlib
import hmac
import secrets


def generate_token(num_bytes: int = 32) -> str:
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def constant_time_equals(a: str | None, b: str | None) -> bool:
    if not a or not b:
        return False
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))
