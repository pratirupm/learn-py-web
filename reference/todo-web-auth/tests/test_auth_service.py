from __future__ import annotations

from todo_web.auth import AuthService


def make_service(db, settings, hasher, clock) -> AuthService:
    return AuthService(db, settings, hasher, clock)


def test_session_lifecycle(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")

    token = service.create_session(user.id)
    current = service.session_user(token)
    assert current is not None
    assert current.id == user.id

    service.delete_session(token)
    assert service.session_user(token) is None


def test_session_expires(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")
    token = service.create_session(user.id)

    clock.advance(settings.session_ttl + 1)

    assert service.session_user(token) is None
    assert db.queries.session_by_hash(token_hash=service.token_hash(token)) is None


def test_authenticate_success_and_failure(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    service.create_user("ada@example.com", "correct horse battery staple")

    assert service.authenticate("ada@example.com", "correct horse battery staple")
    assert service.authenticate("ada@example.com", "wrong") is None
    assert service.authenticate("nobody@example.com", "wrong") is None


def test_reset_lifecycle(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")

    token = service.create_reset(user.id)
    reset = service.reset_by_token(token)
    assert reset is not None

    service.reset_password(reset, "a brand new passphrase")
    assert (
        service.authenticate("ada@example.com", "correct horse battery staple") is None
    )
    assert service.authenticate("ada@example.com", "a brand new passphrase") is not None
    assert service.reset_by_token(token) is None


def test_new_reset_invalidates_old_tokens(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")
    first = service.create_reset(user.id)
    second = service.create_reset(user.id)

    assert service.reset_by_token(first) is None
    assert service.reset_by_token(second) is not None


def test_reset_is_consumed_once(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")
    token = service.create_reset(user.id)
    reset = service.reset_by_token(token)
    assert reset is not None

    assert service.reset_password(reset, "a brand new passphrase") is True
    assert service.reset_password(reset, "another brand new passphrase") is False


def test_reset_expires(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")
    token = service.create_reset(user.id)

    clock.advance(settings.reset_ttl + 1)

    assert service.reset_by_token(token) is None


def test_reset_deletes_sessions(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    user = service.create_user("ada@example.com", "correct horse battery staple")
    session = service.create_session(user.id)
    reset_token = service.create_reset(user.id)
    reset = service.reset_by_token(reset_token)
    assert reset is not None

    service.reset_password(reset, "a brand new passphrase")

    assert service.session_user(session) is None


def test_token_hash_is_deterministic_and_one_way(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    token = "raw-token"

    assert service.token_hash(token) == service.token_hash(token)
    assert service.token_hash(token) != token
    assert len(service.token_hash(token)) == 64


def test_password_hashes_use_unique_salts(db, settings, hasher, clock) -> None:
    service = make_service(db, settings, hasher, clock)
    first = service.hash_password("correct horse battery staple")
    second = service.hash_password("correct horse battery staple")

    assert first.startswith("$argon2id$")
    assert second.startswith("$argon2id$")
    assert first != second
