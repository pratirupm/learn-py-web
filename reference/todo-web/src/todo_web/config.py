"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed settings for the todo app.

    Environment variables such as ``DATABASE_PATH`` and ``PORT`` override the
    defaults. A local ``.env`` file is read when present.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("todos.db")
    secret_key: SecretStr = SecretStr("dev-only-change-me")
    base_url: str = "http://127.0.0.1:3000"
    secure_cookies: bool = False
    port: int = 3000
    app_env: Literal["development", "production"] = "development"
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"
