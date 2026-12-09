from __future__ import annotations

import logging

from sqlalchemy.exc import OperationalError

from todo_web.security import CSRF, RateLimiter

from .conftest import FakeClock, auth_client


def test_rate_limiter_allows_then_blocks() -> None:
    clock = FakeClock()
    limiter = RateLimiter(clock)

    assert limiter.retry_after("login", 2, 10) == 0
    assert limiter.retry_after("login", 2, 10) == 0
    assert limiter.retry_after("login", 2, 10) > 0

    assert limiter.retry_after("other", 2, 10) == 0


def test_rate_limiter_window_resets() -> None:
    clock = FakeClock()
    limiter = RateLimiter(clock)

    assert limiter.retry_after("login", 1, 10) == 0
    assert limiter.retry_after("login", 1, 10) > 0
    clock.advance(10)
    assert limiter.retry_after("login", 1, 10) == 0


def test_csrf_tokens_are_bound_and_compared() -> None:
    csrf = CSRF("a-secret-key", max_age=60)
    token = csrf.issue("session-hash")

    assert csrf.validate(token, token, "session-hash")
    assert not csrf.validate(token, token, "other-session")
    assert not csrf.validate(token, token + "x", "session-hash")
    assert not csrf.validate(None, token, "session-hash")
    assert not csrf.validate(token, None, "session-hash")
    assert not csrf.validate("forged", "forged", "session-hash")


def test_invalid_filter_is_400(client) -> None:
    auth_client(client)

    assert client.get("/?filter=lol").status_code == 400


def test_security_headers_allow_local_scripts_and_fonts(client) -> None:
    auth_client(client)
    response = client.get("/")

    policy = response.headers["Content-Security-Policy"]
    assert "script-src 'self'" in policy
    assert "font-src 'self'" in policy
    assert "unsafe-inline" not in policy
    assert "unsafe-eval" not in policy


def test_405_keeps_the_allow_header(client) -> None:
    response = client.get("/todos")

    assert response.status_code == 405
    assert response.headers["Allow"]


def test_reset_token_is_redacted_from_request_logs(client, caplog) -> None:
    token = "SUPER-SECRET-RESET-TOKEN"
    with caplog.at_level(logging.INFO, logger="todo_web"):
        client.get(f"/reset-password/{token}")

    for record in caplog.records:
        assert token not in record.getMessage()
        assert token not in str(getattr(record, "path", ""))


def test_unhandled_error_is_generic_and_logged(app, client, caplog) -> None:
    @app.get("/boom")
    def boom() -> str:
        raise RuntimeError("secret detail")

    with caplog.at_level(logging.ERROR):
        response = client.get("/boom")

    assert response.status_code == 500
    assert "Something went wrong." in response.text
    assert "secret detail" not in response.text
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Request-ID"] in response.text
    assert "unhandled server error" in caplog.text
    assert "secret detail" not in caplog.text


def test_database_busy_is_503(app, client) -> None:
    @app.get("/busy")
    def busy() -> str:
        raise OperationalError("SELECT 1", {}, Exception("database is locked"))

    response = client.get("/busy")

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "1"
    assert "database is busy" in response.text
