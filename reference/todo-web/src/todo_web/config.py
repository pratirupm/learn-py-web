"""Typed settings read from the environment."""

from pathlib import Path
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    database_path: Path = Path("todos.db")
    secret_key: SecretStr = SecretStr("dev-only-change-me-at-least-32-bytes")
    base_url: str = "http://127.0.0.1:8000"
    secure_cookies: bool = False
    trust_proxy: bool = False
    port: int = 8000
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"
    session_ttl: int = 60 * 60 * 24 * 14
    reset_ttl: int = 60 * 60
    argon2_time_cost: int = 3
    argon2_memory_cost: int = 64 * 1024
    argon2_parallelism: int = 4

    @model_validator(mode="after")
    def production_requirements(self) -> "Settings":
        if self.app_env != "production":
            return self
        if len(self.secret_key.get_secret_value()) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters in production.")
        if not self.secure_cookies:
            raise ValueError("SECURE_COOKIES must be true in production.")
        if not self.base_url.startswith("https://"):
            raise ValueError("BASE_URL must use https in production.")
        return self
