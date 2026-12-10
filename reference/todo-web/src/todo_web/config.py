"""Typed settings read from the environment."""

from pathlib import Path
from typing import Literal

from pydantic import SecretStr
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
