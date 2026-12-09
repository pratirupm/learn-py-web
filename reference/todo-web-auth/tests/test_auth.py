from __future__ import annotations

import re

from argon2 import PasswordHasher
from pydantic import SecretStr

from todo_web import create_app
from todo_web.auth import AuthService
from todo_web.config import Settings

from .conftest import (
    FakeClock,
    auth_client,
    csrf_token,
    get_csrf,
    login,
    post_form,
    signup,
)

PASSWORD = "correct horse battery staple"


def reset_token_from_mail(mailer) -> str:
    message = mailer.last
    assert message is not None
    match = re.search(r"/reset-password/([A-Za-z0-9_-]+)", message.body)
    assert match, message.body
    return match.group(1)


def test_signup_creates_a_hashed_user(client, db) -> None:
    response = signup(client)

    assert response.status_code == 303
    assert response.headers["Location"] == "/login"

    row = db.queries.user_by_email(email="ada@example.com")
    assert row is not None
    assert row["password_hash"].startswith("$argon2id$")
    assert row["password_hash"] != PASSWORD


def test_signup_normalizes_email(client, db) -> None:
    response = signup(client, "  ADA@Example.COM ")

    assert response.status_code == 303
    assert db.queries.user_by_email(email="ada@example.com") is not None
    assert login(client, "ada@example.com").status_code == 303


def test_duplicate_signup_is_generic(client, db) -> None:
    signup(client)
    response = signup(client, "ADA@example.com")

    assert response.status_code == 303
    assert response.headers["Location"] == "/login"
    assert db.queries.user_by_email(email="ada@example.com") is not None


def test_weak_password_is_rejected(client, db) -> None:
    response = signup(client, password="short")

    assert response.status_code == 422
    assert "Password must be at least 12 characters." in response.text
    assert db.queries.user_by_email(email="ada@example.com") is None


def test_invalid_email_is_rejected(client) -> None:
    response = signup(client, "not-an-email")

    assert response.status_code == 422
    assert "email" in response.text


def test_signup_requires_csrf(client, db) -> None:
    response = client.post(
        "/signup",
        data={"email": "ada@example.com", "password": PASSWORD},
    )

    assert response.status_code == 403
    assert db.queries.user_by_email(email="ada@example.com") is None


def test_forged_and_empty_csrf_are_rejected(client, db) -> None:
    token = get_csrf(client, "/signup")

    forged = client.post(
        "/signup",
        data={"email": "a@example.com", "password": PASSWORD, "csrf_token": "forged"},
    )
    empty = client.post(
        "/signup",
        data={"email": "b@example.com", "password": PASSWORD, "csrf_token": ""},
    )

    assert forged.status_code == 403
    assert empty.status_code == 403
    assert db.queries.user_by_email(email="a@example.com") is None
    assert db.queries.user_by_email(email="b@example.com") is None
    assert token


def test_login_sets_a_session_cookie(client) -> None:
    signup(client)
    response = login(client)

    assert response.status_code == 303
    assert response.headers["Location"] == "/"
    cookie = response.headers.get("Set-Cookie", "")
    assert "session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    assert client.get("/").status_code == 200


def test_login_failure_is_generic(client) -> None:
    signup(client)
    response = login(client, password="wrong password")

    assert response.status_code == 422
    assert "Invalid email or password." in response.text
    assert "session=" not in response.headers.get("Set-Cookie", "")


def test_unknown_email_is_generic(client) -> None:
    response = login(client, "nobody@example.com")

    assert response.status_code == 422
    assert "Invalid email or password." in response.text


def test_login_rate_limit(client) -> None:
    signup(client)

    for _ in range(5):
        response = login(client, password="wrong", ip="203.0.113.99")
        assert response.status_code == 422

    response = login(client, password="wrong", ip="203.0.113.99")
    assert response.status_code == 429
    assert response.headers["Retry-After"]


def test_login_aggregate_ip_rate_limit(client) -> None:
    for index in range(20):
        response = login(client, f"nobody{index}@example.com", password="wrong")
        assert response.status_code == 422

    response = login(client, "blocked@example.com", password="wrong")
    assert response.status_code == 429
    assert response.headers["Retry-After"]


def test_signup_rate_limit(client) -> None:
    for index in range(5):
        response = signup(client, f"user{index}@example.com")
        assert response.status_code == 303

    response = signup(client, "blocked@example.com")
    assert response.status_code == 429
    assert response.headers["Retry-After"]


def test_logout_clears_the_session(client) -> None:
    auth_client(client)
    token = csrf_token(client.get("/").text)

    response = client.post("/logout", data={"csrf_token": token})
    assert response.status_code == 303
    assert response.headers["Location"] == "/login"

    follow = client.get("/")
    assert follow.status_code == 303
    assert follow.headers["Location"] == "/login"


def test_anonymous_index_redirects_to_login(client) -> None:
    response = client.get("/")

    assert response.status_code == 303
    assert response.headers["Location"] == "/login"


def test_login_rotates_the_session_cookie(client) -> None:
    auth_client(client)
    first = client.get_cookie("session")
    assert first is not None

    token = csrf_token(client.get("/").text)
    response = client.post(
        "/login",
        data={"email": "ada@example.com", "password": PASSWORD, "csrf_token": token},
    )
    assert response.status_code == 303

    second = client.get_cookie("session")
    assert second is not None
    assert first.value != second.value


def test_session_expires_and_is_cleared(client, clock, settings) -> None:
    auth_client(client)
    clock.advance(settings.session_ttl + 1)

    response = client.get("/")
    assert response.status_code == 303
    assert response.headers["Location"] == "/login"


def test_two_users_cannot_see_or_touch_each_others_todos(app, client) -> None:
    auth_client(client, "ada@example.com")
    post_form(client, "/todos", {"title": "ada task"}, page="/")
    assert "ada task" in client.get("/").text

    other = app.test_client()
    auth_client(other, "grace@example.com")

    assert "ada task" not in other.get("/").text

    token = get_csrf(other, "/")
    assert other.post("/todos/1/toggle", data={"csrf_token": token}).status_code == 404
    assert other.post("/todos/1/delete", data={"csrf_token": token}).status_code == 404
    assert other.get("/todos/1/edit").status_code == 404
    assert other.get("/todos/1/delete").status_code == 404


def test_todo_crud_for_a_signed_in_user(client) -> None:
    auth_client(client)
    post_form(client, "/todos", {"title": "first"}, page="/")

    token = get_csrf(client, "/")
    assert client.post("/todos/1/toggle", data={"csrf_token": token}).status_code == 303
    assert "<del>first</del>" in client.get("/").text

    assert client.get("/todos/1/edit").status_code == 200
    post_form(client, "/todos/1", {"title": "renamed"}, page="/todos/1/edit")
    assert "renamed" in client.get("/").text

    token = get_csrf(client, "/")
    assert client.post("/todos/1/delete", data={"csrf_token": token}).status_code == 303
    assert "renamed" not in client.get("/").text


def test_category_round_trip_for_a_signed_in_user(client) -> None:
    auth_client(client)
    post_form(
        client,
        "/todos",
        {"title": "categorized", "category": "work"},
        page="/",
    )
    assert "Work" in client.get("/").text

    page = client.get("/todos/1/edit").text
    assert 'value="work" selected' in page

    post_form(
        client,
        "/todos/1",
        {"title": "reclassified", "category": "learn"},
        page="/todos/1/edit",
    )
    page = client.get("/todos/1/edit").text
    assert 'value="learn" selected' in page
    assert 'value="work" selected' not in page


def test_delete_confirmation_requires_the_post(client) -> None:
    auth_client(client)
    post_form(client, "/todos", {"title": "delete me"}, page="/")

    page = client.get("/todos/1/delete")
    assert page.status_code == 200
    assert "delete me" in page.text
    assert 'action="/todos/1/delete"' in page.text
    assert "delete me" in client.get("/").text

    token = get_csrf(client, "/")
    response = client.post("/todos/1/delete", data={"csrf_token": token})
    assert response.status_code == 303
    assert "delete me" not in client.get("/").text
    assert client.get("/todos/1/delete").status_code == 404


def test_forgot_password_sends_a_link_but_is_generic(client, mailer) -> None:
    signup(client)
    response = post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )

    assert response.status_code == 200
    assert "If that email is registered" in response.text
    assert mailer.last is not None
    assert "/reset-password/" in mailer.last.body


def test_forgot_password_unknown_email_sends_nothing(client, mailer) -> None:
    response = post_form(
        client,
        "/forgot-password",
        {"email": "nobody@example.com"},
        page="/forgot-password",
    )

    assert response.status_code == 200
    assert "If that email is registered" in response.text
    assert mailer.last is None


def test_reset_password_changes_the_password(client, mailer) -> None:
    signup(client)
    post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )
    token = reset_token_from_mail(mailer)

    page = client.get(f"/reset-password/{token}")
    assert page.status_code == 200

    response = post_form(
        client,
        f"/reset-password/{token}",
        {"password": "a brand new passphrase"},
        page=f"/reset-password/{token}",
    )
    assert response.status_code == 303
    assert response.headers["Location"] == "/login"

    assert login(client, password=PASSWORD).status_code == 422
    assert login(client, password="a brand new passphrase").status_code == 303


def test_reset_token_is_single_use(client, mailer) -> None:
    signup(client)
    post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )
    token = reset_token_from_mail(mailer)

    post_form(
        client,
        f"/reset-password/{token}",
        {"password": "a brand new passphrase"},
        page=f"/reset-password/{token}",
    )

    assert client.get(f"/reset-password/{token}").status_code == 400


def test_reset_token_expires(client, mailer, clock, settings) -> None:
    signup(client)
    post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )
    token = reset_token_from_mail(mailer)
    clock.advance(settings.reset_ttl + 1)

    assert client.get(f"/reset-password/{token}").status_code == 400


def test_reset_invalidates_sessions(client, mailer) -> None:
    auth_client(client)
    post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )
    token = reset_token_from_mail(mailer)

    post_form(
        client,
        f"/reset-password/{token}",
        {"password": "a brand new passphrase"},
        page=f"/reset-password/{token}",
    )

    assert client.get("/").status_code == 303


def test_session_and_reset_tokens_are_hashed_at_rest(client, db, mailer) -> None:
    auth_client(client)
    cookie = client.get_cookie("session")
    assert cookie is not None
    assert db.queries.session_by_hash(token_hash=cookie.value) is None
    assert db.queries.session_by_hash(token_hash=AuthService.token_hash(cookie.value))

    post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )
    token = reset_token_from_mail(mailer)
    assert db.queries.reset_by_hash(token_hash=token) is None
    assert db.queries.reset_by_hash(token_hash=AuthService.token_hash(token))


def test_argon2_prefix_and_unique_salts(client, db) -> None:
    signup(client, "ada@example.com")
    signup(client, "grace@example.com")

    ada = db.queries.user_by_email(email="ada@example.com")
    grace = db.queries.user_by_email(email="grace@example.com")
    assert ada is not None and grace is not None
    assert ada["password_hash"].startswith("$argon2id$")
    assert grace["password_hash"].startswith("$argon2id$")
    assert ada["password_hash"] != grace["password_hash"]


def test_security_headers_are_present(client) -> None:
    response = client.get("/login")

    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Referrer-Policy"] == "same-origin"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["X-Request-ID"]


def test_hsts_and_secure_cookie_only_in_production(
    tmp_path,
    clock: FakeClock,
    hasher: PasswordHasher,
    mailer,
) -> None:
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "secure-auth.db",
        secret_key=SecretStr("x" * 40),
        base_url="https://testserver",
        secure_cookies=True,
        app_env="production",
    )
    app = create_app(settings, mailer=mailer, hasher=hasher, clock=clock)
    try:
        client = app.test_client()
        response = client.get("/login")
        assert response.headers["Strict-Transport-Security"].startswith("max-age=")
        cookie = response.headers.get("Set-Cookie", "")
        assert "__Host-csrf=" in cookie
        assert "Secure" in cookie
    finally:
        app.extensions["db"].close()


def test_sql_injection_title_is_stored_as_text(client) -> None:
    auth_client(client)
    payload = "'; DROP TABLE todos; --"

    post_form(client, "/todos", {"title": payload}, page="/")
    body = client.get("/").text
    assert "DROP TABLE todos" in body
    assert "&#39;; DROP TABLE todos; --" in body
    assert client.get("/").status_code == 200


def test_xss_title_is_escaped(client) -> None:
    auth_client(client)
    payload = "<script>alert(1)</script>"

    post_form(client, "/todos", {"title": payload}, page="/")
    body = client.get("/").text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert payload not in body


def test_wrong_methods_and_oversized_request(client) -> None:
    auth_client(client)

    assert client.get("/todos").status_code == 405
    token = get_csrf(client, "/")
    assert client.post("/", data={"csrf_token": token}).status_code == 405
    assert (
        client.post(
            "/todos",
            data={"csrf_token": token, "title": "x" * 20_000},
        ).status_code
        == 413
    )


def test_edit_validation_keeps_draft(client) -> None:
    auth_client(client)
    post_form(client, "/todos", {"title": "keep me"}, page="/")

    response = post_form(
        client,
        "/todos/1",
        {"title": "  "},
        page="/todos/1/edit",
    )
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text
