from __future__ import annotations

import pytest
from pydantic import SecretStr, ValidationError

from todo_web.config import Settings
from todo_web.domain import check_password


def test_dev_and_production_cookie_names(tmp_path) -> None:
    dev = Settings(_env_file=None, database_path=tmp_path / "dev.db")
    prod = Settings(
        _env_file=None,
        database_path=tmp_path / "prod.db",
        secret_key=SecretStr("x" * 40),
        secure_cookies=True,
        base_url="https://example.com",
        app_env="production",
    )

    assert dev.session_cookie_name == "session"
    assert dev.csrf_cookie_name == "csrf"
    assert prod.session_cookie_name == "__Host-session"
    assert prod.csrf_cookie_name == "__Host-csrf"
    assert prod.session_ttl == 30 * 86400
    assert prod.reset_ttl == 60 * 60


def test_production_requires_a_strong_secret(tmp_path) -> None:
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            database_path=tmp_path / "prod.db",
            secret_key=SecretStr("short"),
            secure_cookies=True,
            app_env="production",
        )


def test_production_rejects_insecure_cookies(tmp_path) -> None:
    with pytest.raises(ValidationError, match="SECURE_COOKIES"):
        Settings(
            _env_file=None,
            database_path=tmp_path / "prod.db",
            secret_key=SecretStr("x" * 40),
            secure_cookies=False,
            base_url="https://example.com",
            app_env="production",
        )


def test_production_rejects_http_base_url(tmp_path) -> None:
    with pytest.raises(ValidationError, match="BASE_URL"):
        Settings(
            _env_file=None,
            database_path=tmp_path / "prod.db",
            secret_key=SecretStr("x" * 40),
            secure_cookies=True,
            base_url="http://example.com",
            app_env="production",
        )


def test_production_rejects_the_example_secret(tmp_path) -> None:
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            _env_file=None,
            database_path=tmp_path / "prod.db",
            secret_key=SecretStr("replace-with-a-long-random-value"),
            secure_cookies=True,
            base_url="https://example.com",
            app_env="production",
        )


def test_environment_overrides_defaults(monkeypatch) -> None:
    monkeypatch.setenv("PORT", "4321")
    settings = Settings(_env_file=None)

    assert settings.port == 4321


def test_password_bounds() -> None:
    assert check_password("correct horse battery staple") == (
        "correct horse battery staple"
    )

    with pytest.raises(ValueError, match="at least 12"):
        check_password("short")

    with pytest.raises(ValueError, match="too long"):
        check_password("x" * 201)
