import pytest
from pydantic import ValidationError

from todo_web.config import Settings


def test_production_rejects_an_http_base_url() -> None:
    with pytest.raises(ValidationError, match="https"):
        Settings(
            app_env="production",
            secret_key="x" * 40,
            secure_cookies=True,
            base_url="http://example.com",
        )


def test_production_rejects_insecure_cookies() -> None:
    with pytest.raises(ValidationError, match="SECURE_COOKIES"):
        Settings(
            app_env="production",
            secret_key="x" * 40,
            secure_cookies=False,
            base_url="https://example.com",
        )


def test_production_accepts_secure_settings() -> None:
    settings = Settings(
        app_env="production",
        secret_key="x" * 40,
        secure_cookies=True,
        base_url="https://example.com",
    )
    assert settings.secure_cookies is True
