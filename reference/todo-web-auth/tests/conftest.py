from __future__ import annotations

from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path

import pytest
from argon2 import PasswordHasher
from pydantic import SecretStr

from todo_web import create_app
from todo_web.clock import Clock
from todo_web.config import Settings
from todo_web.db import Database
from todo_web.mailer import RecordingMailer


class FakeClock(Clock):
    def __init__(self) -> None:
        self.value = 1_700_000_000
        self.mono = 0.0

    def now(self) -> int:
        return self.value

    def monotonic(self) -> float:
        return self.mono

    def advance(self, seconds: int) -> None:
        self.value += seconds
        self.mono += seconds


class _CSRFExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.token: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "input":
            return
        values = dict(attrs)
        if values.get("name") == "csrf_token":
            self.token = values.get("value")


def csrf_token(html: str) -> str:
    parser = _CSRFExtractor()
    parser.feed(html)
    assert parser.token, "csrf_token input not found"
    return parser.token


def get_csrf(client, path: str) -> str:
    response = client.get(path)
    assert response.status_code == 200, (path, response.status_code)
    return csrf_token(response.text)


def post_form(client, path: str, data: dict[str, str], page: str | None = None):
    token = get_csrf(client, page or path)
    return client.post(path, data={**data, "csrf_token": token})


def signup(
    client,
    email: str = "ada@example.com",
    password: str = "correct horse battery staple",
):
    return post_form(client, "/signup", {"email": email, "password": password})


def login(
    client,
    email: str = "ada@example.com",
    password: str = "correct horse battery staple",
    *,
    ip: str = "203.0.113.10",
):
    token = get_csrf(client, "/login")
    return client.post(
        "/login",
        data={"email": email, "password": password, "csrf_token": token},
        environ_base={"REMOTE_ADDR": ip},
    )


def auth_client(client, email: str = "ada@example.com"):
    signup(client, email)
    response = login(client, email)
    assert response.status_code == 303
    return client


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def hasher() -> PasswordHasher:
    return PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


@pytest.fixture
def mailer() -> RecordingMailer:
    return RecordingMailer()


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        _env_file=None,
        database_path=tmp_path / "todos-auth.db",
        secret_key=SecretStr("test-secret-key-with-enough-length"),
        base_url="http://testserver",
        secure_cookies=False,
        app_env="development",
    )


@pytest.fixture
def app(
    settings: Settings,
    clock: FakeClock,
    hasher: PasswordHasher,
    mailer: RecordingMailer,
):
    application = create_app(settings, mailer=mailer, hasher=hasher, clock=clock)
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
def auth(client):
    return auth_client(client)


@pytest.fixture
def live(app) -> Iterator[object]:
    from .support import LiveServer

    server = LiveServer(app)
    yield server
    server.stop()
