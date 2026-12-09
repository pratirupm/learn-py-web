---
title: A server that answers
description: Add Flask, a settings model, and a health route tested without a socket.
---

The store works, but nothing can talk to it yet. A web server listens for
requests, reads them, and writes responses. Flask gives us a router and a small
vocabulary for those two sides.

We start with one route: `/health`. It answers `ok`. That sounds too small to
matter, but it is the first contract between the app and the outside world. Load
balancers, containers, and your own tests all ask the same question: is this
process alive?

The test for it does not open a port. It sends a request straight into the app.
That keeps the test fast and removes a whole class of failures: busy ports,
firewalls, and machines where `127.0.0.1` means something unusual.

## New words

| Word | Meaning |
|---|---|
| HTTP | the request/response protocol a browser uses |
| request | a method, path, headers, and optional body |
| response | a status, headers, and body |
| method | what a request wants, such as `GET` or `POST` |
| status code | a three-digit result such as `200` or `404` |
| router | the map from path and method to view |
| view | a function that answers a request |
| WSGI | the interface between Python web apps and servers |
| test client | a fake browser that calls the app without a socket |

## Add the dependencies

```console
$ uv add flask pydantic-settings waitress
$ uv add --dev pytest-cov ruff ty
```

Flask brings the router, the request object, and the test client.
`pydantic-settings` reads environment variables into a typed model. Waitress is
the production server used later; it is added now so the run command works.
`pytest-cov` adds coverage, `ruff` is the linter, and `ty` is the type checker
behind `uv check`.

## The test fixtures

The router test uses a `client` fixture. Add `tests/conftest.py`:

```python title="tests/conftest.py"
from pathlib import Path

import pytest
from pydantic import SecretStr

from todo_web import create_app
from todo_web.config import Settings
from todo_web.db import Database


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
```

`tmp_path` is a pytest fixture that gives each test a fresh folder. The `app`
fixture closes the database after the test. Each test gets its own app, so one
test cannot see another test's rows.

## The settings

`src/todo_web/config.py` defines the values the app needs at startup:

```python title="src/todo_web/config.py"
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("todos.db")
    secret_key: SecretStr = SecretStr("dev-only-change-me")
    base_url: str = "http://127.0.0.1:3000"
    secure_cookies: bool = False
    port: int = 3000
    app_env: Literal["development", "production"] = "development"
    ...
```

`DATABASE_PATH`, `PORT`, and the rest can be set in the environment. A `.env`
file is read when present. The `SecretStr` keeps the value out of a `repr`.

## The behavior

`GET /health` returns `200 OK` with the body `ok`.

Write the test in `tests/test_router.py`:

```python title="tests/test_router.py"
def test_health_returns_ok(client) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.text == "ok"
```

The `client` fixture is a Flask test client. It sends a request to the app
object and returns a response without opening a port.

## The app factory

`src/todo_web/__init__.py` builds the app:

```python title="src/todo_web/__init__.py"
from flask import Flask

from . import errors, log
from .config import Settings
from .db import Database
from .web import bp


def create_app(settings: Settings | None = None) -> Flask:
    current_settings = settings or Settings()
    log.configure(current_settings)

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["SETTINGS"] = current_settings
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    database = Database(current_settings.database_path)
    app.extensions["db"] = database
    app.extensions["settings"] = current_settings

    app.register_blueprint(bp)
    errors.register(app)
    log.install_request_logging(app)

    return app
```

An app factory makes tests independent: each test builds a fresh app with a
temporary database. The factory also keeps the production entry point small.

## The glue

The routes share a few small helpers. Put them near the top of `web.py`:

```python title="src/todo_web/web.py"
from __future__ import annotations

import time
from typing import cast

from flask import Blueprint, current_app, redirect, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError

from .components.todos import edit_page, index_page
from .db import Database
from .domain import TodoFilter
from .errors import AppError, NotFound
from .forms import TodoForm, TodoQuery, first_error
from .models import Todo

bp = Blueprint("web", __name__)


def get_db() -> Database:
    return cast(Database, current_app.extensions["db"])


def _todos(done: int | None) -> list[Todo]:
    return [Todo.model_validate(row) for row in get_db().queries.list_todos(done=done)]


def _active_count() -> int:
    return get_db().queries.count_todos(done=0)


def _filter() -> tuple[TodoQuery | None, str | None]:
    try:
        return TodoQuery.model_validate(request.args.to_dict()), None
    except ValidationError:
        return None, "Invalid filter."
```

`first_error` lives in `forms.py`:

```python title="src/todo_web/forms.py"
def first_error(exc: ValidationError, field: str = "title") -> str:
    return form_errors(exc).get(field, "Invalid value.")
```

These helpers are small on purpose: one place to read the database, one place to
validate the filter, and one place to choose a form message.

## The route

<!-- verify: src/todo_web/web.py -->
```python title="src/todo_web/web.py"
@bp.get("/health")
def health() -> str:
    return "ok"
```

A view returns a string, a response, or a tuple of body and status. Flask turns
the string into a `200` response with a text body. Later views return HTML and
redirects.

## Run the app

`src/todo_web/__main__.py` starts waitress:

```python title="src/todo_web/__main__.py"
from waitress import serve

from . import create_app
from .config import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings)
    serve(app, host="127.0.0.1", port=settings.port, threads=4)


if __name__ == "__main__":
    main()
```

Start it:

```console
$ uv run python -m todo_web
```

In another terminal:

```console
$ curl http://127.0.0.1:3000/health
ok
```

Stop it with `Ctrl+C`. The server is alive.

## If something went wrong

**`ModuleNotFoundError: No module named 'flask'`**: the dependency is missing.
Run `uv add flask` from the project folder.

**`Address already in use`**: another process holds port 3000. Run with
`PORT=3001 uv run python -m todo_web`.

**`GET /health` returns 404**: the route is not registered, or the server is
running an old process. Stop it and start again.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/__init__.py src/todo_web/__main__.py src/todo_web/config.py src/todo_web/web.py tests/test_router.py
$ git commit -m "Add a health route"
```

Next, the server needs a page to answer with.

Next: [HTML from Python](/learn-py-web/part-3/html-from-python/).
