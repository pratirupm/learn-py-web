---
title: Auth test harness
description: The helpers that make signup, login, CSRF, and two-user tests short.
---

An auth test spends most of its lines on setup: sign up, log in, fetch a CSRF
token, keep the cookie. A small harness moves that setup out of each test and
keeps the assertion visible.

## The fixtures

The auth app's `tests/conftest.py` builds a fresh app with a fast hasher, a
recording mailer, and a fake clock:

```python title="tests/conftest.py"
import pytest
from argon2 import PasswordHasher
from pydantic import SecretStr

from todo_web import create_app
from todo_web.config import Settings
from todo_web.db import Database
from todo_web.mailer import RecordingMailer


class FakeClock:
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


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def hasher() -> PasswordHasher:
    return PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)


@pytest.fixture
def mailer() -> RecordingMailer:
    return RecordingMailer()
```

```python title="tests/conftest.py"
@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        _env_file=None,
        database_path=tmp_path / "todos-auth.db",
        secret_key=SecretStr("test-secret-key-with-enough-length"),
        base_url="http://testserver",
        secure_cookies=False,
        app_env="development",
    )


@pytest.fixture
def app(settings, clock, hasher, mailer):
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
```

Add an empty `tests/__init__.py` so the relative imports in the harness work.
The `signup`, `login`, `auth_client`, `get_csrf`, and `post_form` helpers live
beside these fixtures; they use the app's own pages to obtain the CSRF token,
so the tests never hard-code a token.

## The helpers

| Helper | Purpose |
|---|---|
| `signup(client, email, password)` | fetch the form, post it, return the response |
| `login(client, email, password)` | fetch the login form, post it |
| `auth_client(client, email)` | sign up and log in |
| `get_csrf(client, path)` | fetch a page and read the hidden token |
| `csrf_token(html)` | parse a token from HTML |
| `post_form(client, path, data, page)` | post with the token from a page |
| `reset_token_from_mail(mailer)` | pull the link out of the recorded message |

## The CSRF parser

The token is a hidden input. A small `HTMLParser` finds it without a third-party
dependency:

```python title="tests/conftest.py"
class _CSRFExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.token: str | None = None

    def handle_starttag(self, tag, attrs) -> None:
        if tag != "input":
            return
        values = dict(attrs)
        if values.get("name") == "csrf_token":
            self.token = values.get("value")
```

The parser does not depend on attribute order. A regular expression would be
shorter but more fragile. The rest of the harness builds on it:

```python title="tests/conftest.py"
import re

PASSWORD = "correct horse battery staple"


def csrf_token(html: str) -> str:
    parser = _CSRFExtractor()
    parser.feed(html)
    assert parser.token, "csrf_token input not found"
    return parser.token


def get_csrf(client, path: str) -> str:
    response = client.get(path)
    assert response.status_code == 200
    return csrf_token(response.text)


def post_form(client, path: str, data: dict[str, str], page: str | None = None):
    token = get_csrf(client, page or path)
    return client.post(path, data={**data, "csrf_token": token})


def signup(client, email="ada@example.com", password=PASSWORD):
    return post_form(client, "/signup", {"email": email, "password": password})


def login(
    client,
    email="ada@example.com",
    password=PASSWORD,
    *,
    ip: str = "203.0.113.10",
):
    token = get_csrf(client, "/login")
    return client.post(
        "/login",
        data={"email": email, "password": password, "csrf_token": token},
        environ_base={"REMOTE_ADDR": ip},
    )


def auth_client(client, email="ada@example.com"):
    signup(client, email)
    response = login(client, email)
    assert response.status_code == 303
    return client


def reset_token_from_mail(mailer) -> str:
    message = mailer.last
    assert message is not None
    match = re.search(r"/reset-password/([A-Za-z0-9_-]+)", message.body)
    assert match, message.body
    return match.group(1)
```

## A test with the harness

```python title="tests/test_auth.py"
def test_forgot_password_sends_a_link(client, mailer) -> None:
    signup(client)
    response = post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )

    assert response.status_code == 200
    assert mailer.last is not None
    assert "/reset-password/" in mailer.last.body
```

The test says what matters: a generic response and a message with a link. The
form fetch, token, and cookie are the harness's job.

## Two users

A second client is a second browser:

```python title="tests/test_auth.py"
other = app.test_client()
auth_client(other, "grace@example.com")
```

The same app and database serve both clients. The test can prove that one
client's task is invisible to the other, and that a foreign id returns `404`.

## Rate limits

Use a distinct client address for a rate-limit test so another test's attempts
do not count:

```python
client.post(
    "/login",
    data=form,
    environ_base={"REMOTE_ADDR": "203.0.113.99"},
)
```

The limiter key includes the address. A test that does not set one uses the
default test address and can collide with another test in the same app.

## Time

Expiry and rate-limit windows use a fake clock:

```python
clock.advance(settings.session_ttl + 1)
```

No test sleeps. The clock is injected into the auth service and the limiter at
app creation.

## Passwords

Production uses Argon2 defaults. Tests use a fast hasher:

```python
PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)
```

The PHC prefix is still `$argon2id$`, so a test can assert the algorithm without
paying the full cost on every signup.

Next: [the finished app](/learn-py-web/appendix/finished-app/).
