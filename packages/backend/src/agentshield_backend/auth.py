"""API-key authentication and password hashing (stdlib only)."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from dataclasses import dataclass

from fastapi import Header, HTTPException, Request
from sqlalchemy import select

from .models import User

PBKDF2_ITERATIONS = 200_000
API_KEY_PREFIX = "as_live_"
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class AuthUser:
    id: int
    email: str
    plan: str


def validate_email(email: str) -> str:
    email = email.strip().lower()
    if not _EMAIL_RE.match(email):
        raise ValueError("invalid email address")
    return email


def hash_password(password: str, *, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def generate_api_key() -> str:
    return API_KEY_PREFIX + secrets.token_urlsafe(32)


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def optional_user(
    request: Request, x_api_key: str | None = Header(default=None)
) -> AuthUser | None:
    """Resolve the API key to a user.

    When ``AGENTSHIELD_AUTH_REQUIRED`` is off (the local-first default), a
    missing key means anonymous access; an invalid key is always rejected.
    """
    db = request.app.state.db
    settings = request.app.state.settings

    if x_api_key:
        with db.session() as session:
            user = session.scalar(
                select(User).where(User.api_key_hash == hash_api_key(x_api_key))
            )
            if user is None:
                raise HTTPException(status_code=401, detail="invalid API key")
            return AuthUser(id=user.id, email=user.email, plan=user.plan)

    if settings.auth_required:
        raise HTTPException(status_code=401, detail="API key required")
    return None


def require_user(
    request: Request, x_api_key: str | None = Header(default=None)
) -> AuthUser:
    """Dependency for endpoints that always need an authenticated user."""
    user = optional_user(request, x_api_key)
    if user is None:
        raise HTTPException(status_code=401, detail="API key required")
    return user
