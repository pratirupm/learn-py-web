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
$ uv add flask pydantic-settings
```

Flask brings the router, the request object, and the test client.
`pydantic-settings` reads environment variables into a typed model.

## The settings

`src/todo_web/config.py` defines the values the app needs at startup:

```python title="src/todo_web/config.py"
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("todos.db")
    secret_key: SecretStr = SecretStr("dev-only-change-me")
    base_url: str = "http://127.0.0.1:3000"
    secure_cookies: bool = False
    port: int = 3000
    app_env: Literal["development", "production"] = "development"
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
def create_app(settings: Settings | None = None) -> Flask:
    current_settings = settings or Settings()

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["SETTINGS"] = current_settings
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    database = Database(current_settings.database_path)
    app.extensions["db"] = database
    app.extensions["settings"] = current_settings

    app.register_blueprint(bp)
    errors.register(app)

    return app
```

An app factory makes tests independent: each test builds a fresh app with a
temporary database. The factory also keeps the production entry point small.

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
