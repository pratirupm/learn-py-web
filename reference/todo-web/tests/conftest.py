from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from pydantic import SecretStr

from todo_web import create_app
from todo_web.config import Settings
from todo_web.db import Database

from .support import LiveServer


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        database_path=tmp_path / "todos.db",
        secret_key=SecretStr("test-secret"),
        base_url="http://testserver",
        secure_cookies=False,
        app_env="development",
    )


@pytest.fixture
def app(settings: Settings):
    application = create_app(settings)
    application.config.update(TESTING=True, PROPAGATE_EXCEPTIONS=False)
    yield application
    database: Database = application.extensions["db"]
    database.close()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app) -> Database:
    return app.extensions["db"]


@pytest.fixture
def live(app) -> Iterator[LiveServer]:
    server = LiveServer(app)
    yield server
    server.stop()
