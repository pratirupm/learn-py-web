"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings for the authenticated todo app."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("todos-auth.db")
    secret_key: SecretStr = SecretStr("dev-only-change-me")
    base_url: str = "http://127.0.0.1:3000"
    secure_cookies: bool = False
    trust_proxy: bool = False
    port: int = 3000
    app_env: Literal["development", "production"] = "development"
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"

    session_days: int = 30
    reset_minutes: int = 60
    csrf_max_age: int = 7200

    login_limit: int = 5
    login_window: int = 900
    login_ip_limit: int = 20
    login_ip_window: int = 900
    signup_limit: int = 5
    signup_window: int = 3600
    forgot_limit: int = 5
    forgot_window: int = 3600
    reset_limit: int = 10
    reset_window: int = 3600

    @property
    def session_cookie_name(self) -> str:
        return "__Host-session" if self.secure_cookies else "session"

    @property
    def csrf_cookie_name(self) -> str:
        return "__Host-csrf" if self.secure_cookies else "csrf"

    @property
    def session_ttl(self) -> int:
        return self.session_days * 86400

    @property
    def reset_ttl(self) -> int:
        return self.reset_minutes * 60

    @model_validator(mode="after")
    def production_needs_a_safe_configuration(self) -> Settings:
        if self.app_env != "production":
            return self

        secret = self.secret_key.get_secret_value()
        placeholders = {"dev-only-change-me", "replace-with-a-long-random-value"}
        if len(secret) < 32 or secret in placeholders:
            raise ValueError(
                "SECRET_KEY must be a random value of at least 32 characters "
                "in production."
            )
        if not self.secure_cookies:
            raise ValueError("SECURE_COOKIES must be true in production.")
        if not self.base_url.startswith("https://"):
            raise ValueError("BASE_URL must use https in production.")
        return self
