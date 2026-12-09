"""CSRF, rate limits, security headers, and the current user."""

from __future__ import annotations

import hmac
import logging
import math
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Callable
from functools import wraps
from threading import Lock
from typing import Any, cast

from flask import Flask, Response, current_app, g, redirect, request, url_for
from flask.typing import ResponseReturnValue
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.wrappers import Response as WerkzeugResponse

from .auth import AuthService
from .clock import Clock
from .config import Settings
from .db import Database
from .errors import Forbidden
from .mailer import Mailer
from .models import User

log = logging.getLogger("todo_web")


class RateLimiter:
    """A tiny in-process sliding-window limiter."""

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def retry_after(self, key: str, limit: int, window: int) -> int:
        now = self.clock.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()

            if len(hits) >= limit:
                return max(1, math.ceil(hits[0] + window - now))

            hits.append(now)
            return 0


class CSRF:
    """Signed double-submit tokens bound to the session hash."""

    def __init__(self, secret_key: str, max_age: int) -> None:
        self.serializer = URLSafeTimedSerializer(secret_key, salt="csrf")
        self.max_age = max_age

    def issue(self, sid: str) -> str:
        return self.serializer.dumps({"sid": sid})

    def validate(self, cookie: str | None, form: str | None, sid: str) -> bool:
        if not cookie or not form:
            return False
        if not hmac.compare_digest(cookie, form):
            return False
        try:
            payload = self.serializer.loads(form, max_age=self.max_age)
        except BadSignature:
            return False
        return payload.get("sid") == sid


def get_settings() -> Settings:
    return cast(Settings, current_app.extensions["settings"])


def get_db() -> Database:
    return cast(Database, current_app.extensions["db"])


def get_auth() -> AuthService:
    return cast(AuthService, current_app.extensions["auth"])


def get_limiter() -> RateLimiter:
    return cast(RateLimiter, current_app.extensions["limiter"])


def get_mailer() -> Mailer:
    return cast(Mailer, current_app.extensions["mailer"])


def current_user() -> User | None:
    return cast(User | None, g.get("user"))


def csrf_token() -> str:
    return cast(str, g.get("csrf_token", ""))


def rotate_csrf(sid: str) -> None:
    g.csrf_token = get_csrf().issue(sid)


def get_csrf() -> CSRF:
    return cast(CSRF, current_app.extensions["csrf"])


def session_token() -> str | None:
    return cast(str | None, g.get("session_token"))


def set_session_cookie(response: WerkzeugResponse, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.session_cookie_name,
        token,
        max_age=settings.session_ttl,
        httponly=True,
        samesite="Lax",
        secure=settings.secure_cookies,
        path="/",
    )


def clear_session_cookie(response: WerkzeugResponse) -> None:
    settings = get_settings()
    response.delete_cookie(
        settings.session_cookie_name,
        path="/",
        httponly=True,
        samesite="Lax",
        secure=settings.secure_cookies,
    )


def client_ip() -> str:
    return request.remote_addr or "unknown"


def login_required(
    view: Callable[..., ResponseReturnValue],
) -> Callable[..., ResponseReturnValue]:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> ResponseReturnValue:
        if current_user() is None:
            return redirect(url_for("web.login"), code=303)
        return view(*args, **kwargs)

    return wrapped


def _skip_security() -> bool:
    return request.endpoint in {"web.health", "static"}


def _load_user_and_csrf() -> None:
    settings = get_settings()
    auth = get_auth()
    csrf = get_csrf()

    token = request.cookies.get(settings.session_cookie_name)
    user = auth.session_user(token) if token else None

    g.user = user
    g.session_token = token if user else None
    sid = auth.token_hash(token) if user and token else "anon"
    g.csrf_sid = sid

    existing = request.cookies.get(settings.csrf_cookie_name)

    if request.method in {"GET", "HEAD", "OPTIONS"}:
        if existing and csrf.validate(existing, existing, sid):
            g.csrf_token = existing
        else:
            g.csrf_token = csrf.issue(sid)
        return

    form_token = request.form.get("csrf_token", "")
    if not csrf.validate(existing, form_token, sid):
        raise Forbidden("Invalid form token.")
    g.csrf_token = form_token


def _finish_response(response: Response) -> Response:
    settings = get_settings()
    request_id = getattr(g, "request_id", None) or uuid.uuid4().hex[:12]
    g.request_id = request_id
    response.headers["X-Request-ID"] = request_id

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = (
        "no-referrer" if request.path.startswith("/reset-password/") else "same-origin"
    )
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "font-src 'self'; img-src 'self' data:; form-action 'self'; "
        "frame-ancestors 'none'; base-uri 'none'"
    )
    if settings.secure_cookies or settings.base_url.startswith("https://"):
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )

    if not request.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"

    token = getattr(g, "csrf_token", None)
    if token and request.cookies.get(settings.csrf_cookie_name) != token:
        response.set_cookie(
            settings.csrf_cookie_name,
            token,
            max_age=settings.csrf_max_age,
            httponly=True,
            samesite="Lax",
            secure=settings.secure_cookies,
            path="/",
        )

    if (
        not _skip_security()
        and getattr(g, "user", None) is None
        and request.cookies.get(settings.session_cookie_name)
    ):
        clear_session_cookie(response)

    if not request.path.startswith("/static/"):
        safe_path = (
            "/reset-password/[redacted]"
            if request.path.startswith("/reset-password/")
            else request.path
        )
        log.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": safe_path,
                "status": response.status_code,
                "duration_ms": round(
                    (
                        time.perf_counter()
                        - getattr(g, "request_started", time.perf_counter())
                    )
                    * 1000,
                    1,
                ),
                "user_id": getattr(getattr(g, "user", None), "id", None),
            },
        )

    return response


def register(app: Flask) -> None:
    @app.before_request
    def before_request() -> None:
        g.request_id = uuid.uuid4().hex[:12]
        g.request_started = time.perf_counter()
        if _skip_security():
            g.user = None
            g.session_token = None
            g.csrf_token = None
            return
        _load_user_and_csrf()

    @app.after_request
    def after_request(response: Response) -> Response:
        return _finish_response(response)
