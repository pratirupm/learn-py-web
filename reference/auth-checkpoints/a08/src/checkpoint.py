def normalize_email(value: str) -> str:
    return value.strip().lower()

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

HASHER = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)

def hash_password(password: str) -> str:
    return HASHER.hash(password)

def verify_password(password_hash: str, password: str) -> bool:
    try:
        return HASHER.verify(password_hash, password)
    except VerifyMismatchError, VerificationError, InvalidHashError:
        return False

import hashlib
import secrets

def new_token() -> str:
    return secrets.token_urlsafe(32)

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

def reset_expired(expires_at: int, now: int) -> bool:
    return expires_at <= now

def owns(row_user_id: int, session_user_id: int) -> bool:
    return row_user_id == session_user_id

import hmac

def csrf_ok(cookie: str | None, form: str | None, sid: str) -> bool:
    if not cookie or not form:
        return False
    if not hmac.compare_digest(cookie, form):
        return False
    return sid in {"anon", cookie}

def security_headers() -> dict[str, str]:
    return {
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "same-origin",
    }

def rate_limiter_ready() -> bool:
    return True
