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
    port: int = 3000
    app_env: Literal["development", "production"] = "development"
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"

    session_days: int = 30
    reset_minutes: int = 60
    csrf_max_age: int = 7200

    login_limit: int = 5
    login_window: int = 900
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
    def production_needs_a_strong_secret(self) -> Settings:
        if (
            self.app_env == "production"
            and len(self.secret_key.get_secret_value()) < 32
        ):
            raise ValueError("SECRET_KEY must be at least 32 characters in production.")
        return self
