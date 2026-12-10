from __future__ import annotations

import os
import re
import shutil
import sqlite3
from collections.abc import AsyncIterator
from contextlib import closing
from pathlib import Path

import httpx
import pytest
from alembic import command
from alembic.config import Config

from todo_web import create_app
from todo_web.config import Settings
from todo_web.services.mailer import FakeMailer

APP_DIR = Path(__file__).resolve().parents[1]
CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')


@pytest.fixture(scope="session")
def migrated_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("template") / "template.db"
    old = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = str(path)
    try:
        config = Config(str(APP_DIR / "alembic.ini"))
        config.set_main_option("script_location", str(APP_DIR / "migrations"))
        command.upgrade(config, "head")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        if old is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = old
    return path


@pytest.fixture
def db_path(tmp_path: Path, migrated_template: Path) -> Path:
    path = tmp_path / "todos.db"
    shutil.copy(migrated_template, path)
    return path


@pytest.fixture
def mailer() -> FakeMailer:
    return FakeMailer()


@pytest.fixture
def settings(db_path: Path) -> Settings:
    return Settings(
        app_env="test",
        database_path=db_path,
        secret_key="test-secret-key-at-least-32-bytes-long",
        base_url="http://test",
        secure_cookies=False,
        argon2_time_cost=1,
        argon2_memory_cost=8192,
        argon2_parallelism=1,
    )


@pytest.fixture
async def app(settings: Settings, mailer: FakeMailer) -> AsyncIterator[object]:
    application = create_app(settings, mailer=mailer)
    yield application
    await application.state.db.dispose()


@pytest.fixture
async def client(app) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(
        transport=transport, base_url="http://test", follow_redirects=False
    ) as http:
        yield http


@pytest.fixture
async def db_session(app) -> AsyncIterator[object]:
    async with app.state.db.session() as session:
        yield session


@pytest.fixture
async def user(app, db_session) -> object:
    return await app.state.auth.signup(
        db_session, email="ada@example.com", password="correct horse battery staple"
    )


@pytest.fixture
async def auth_client(app, client: httpx.AsyncClient, db_session, user) -> httpx.AsyncClient:
    token = await app.state.sessions.create(db_session, user_id=user.id)
    client.cookies.set("session", token)
    await client.get("/tasks")
    return client


@pytest.fixture
async def api_token(app, db_session, user) -> str:
    return await app.state.tokens.create(
        db_session,
        user_id=user.id,
        name="test",
        scopes=("todos:read", "todos:write"),
    )


@pytest.fixture
async def api_client(
    app, client: httpx.AsyncClient, api_token: str
) -> AsyncIterator[httpx.AsyncClient]:
    client.headers["Authorization"] = f"Bearer {api_token}"
    yield client


def csrf_from(html: str) -> str:
    match = CSRF_RE.search(html)
    assert match, "no CSRF token in page"
    return match.group(1)
