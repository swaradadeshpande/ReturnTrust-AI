"""
security.py
-----------
Password hashing (bcrypt) and JWT creation/verification.

Passwords are SHA-256 pre-hashed before bcrypt so that bcrypt's 72-byte input
limit can never silently truncate (or, in bcrypt>=5, raise on) long
passphrases.
"""

import base64
import datetime as dt
import hashlib

import bcrypt
import jwt

from app.config import ACCESS_TOKEN_EXPIRE_MINUTES, JWT_ALGORITHM, SECRET_KEY

MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128


def _prepare(password: str) -> bytes:
    return base64.b64encode(hashlib.sha256(password.encode("utf-8")).digest())


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_prepare(password), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_prepare(password), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


# Used to burn the same CPU time when the email doesn't exist, so response
# timing doesn't reveal which emails are registered.
DUMMY_HASH = hash_password("not-a-real-password")


def validate_password_strength(password: str) -> None:
    """Raises ValueError with a user-presentable message."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if password.lower() == password or password.upper() == password:
        raise ValueError("Password must mix upper- and lower-case letters.")
    if not any(c.isdigit() for c in password):
        raise ValueError("Password must contain at least one digit.")


def create_access_token(user_id: int, expires_minutes: int | None = None) -> tuple[str, int]:
    """Returns (token, expires_in_seconds)."""
    minutes = expires_minutes if expires_minutes is not None else ACCESS_TOKEN_EXPIRE_MINUTES
    now = dt.datetime.now(dt.timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + dt.timedelta(minutes=minutes),
        "type": "access",
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token, minutes * 60


def decode_access_token(token: str) -> int:
    """Returns the user id. Raises jwt.PyJWTError for any invalid/expired token."""
    payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub"]})
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("wrong token type")
    return int(payload["sub"])
