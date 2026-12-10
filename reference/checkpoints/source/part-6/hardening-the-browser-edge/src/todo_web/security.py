"""CSRF, security headers, rate limits, and opaque token helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from itsdangerous import BadSignature, URLSafeTimedSerializer
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

CSRF_TTL = 60 * 60 * 8


def new_token(prefix: str = "") -> str:
    return prefix + secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class CSRF:
    def __init__(self, secret: str) -> None:
        self.serializer = URLSafeTimedSerializer(secret, salt="todo-csrf")

    def new(self) -> str:
        return self.serializer.dumps(secrets.token_urlsafe(16))

    def valid_signature(self, token: str | None) -> bool:
        if not token:
            return False
        try:
            self.serializer.loads(token, max_age=CSRF_TTL)
        except BadSignature:
            return False
        return True

    def validate(self, cookie: str | None, form: str | None) -> bool:
        if not cookie or not form:
            return False
        if not hmac.compare_digest(cookie, form):
            return False
        return self.valid_signature(form)


class CSRFMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, csrf: CSRF, *, secure_cookies: bool) -> None:
        super().__init__(app)
        self.csrf = csrf
        self.secure_cookies = secure_cookies

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        token = request.cookies.get("csrf")
        fresh = not self.csrf.valid_signature(token)
        if fresh:
            token = self.csrf.new()
        request.state.csrf_token = token
        response = await call_next(request)
        if fresh and token is not None:
            response.set_cookie(
                "csrf",
                token,
                httponly=True,
                samesite="lax",
                secure=self.secure_cookies,
                max_age=CSRF_TTL,
            )
        return response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, *, production: bool) -> None:
        super().__init__(app)
        self.production = production

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault(
            "Content-Security-Policy",
            (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
            ),
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if self.production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response


class RateLimiter:
    """A small in-process limiter. One container process, one limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window: float) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = [hit for hit in self._hits[key] if hit > now - window]
            if len(hits) >= limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"
