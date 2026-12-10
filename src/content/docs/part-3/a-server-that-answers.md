---
title: A server that answers
description: Build the FastAPI app, a health route, and an async test client.
---

The database is ready. Now the app needs an HTTP front door.

## New words

| Word | Meaning |
| --- | --- |
| ASGI | the async interface between Python web apps and servers |
| Uvicorn | the ASGI server that runs the app |
| app factory | a function that builds and returns the app |
| dependency | a function FastAPI calls before a route |
| lifespan | startup and shutdown work around the app |

## The app factory

<!-- verify: src/todo_web/__init__.py -->
```python title="src/todo_web/__init__.py"
    app = FastAPI(
        title="Todo API",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = current
    app.state.db = Database(current.database_path)
    app.state.csrf = CSRF(current.secret_key.get_secret_value())
    app.state.rate_limiter = RateLimiter()
    app.state.mailer = mailer or ConsoleMailer(show_link=current.app_env != "production")
    app.state.auth = AuthService(current, cast(Mailer, app.state.mailer))
    app.state.sessions = SessionService(current)
    app.state.tokens = TokenService()

    app.add_middleware(CSRFMiddleware, csrf=app.state.csrf, secure_cookies=current.secure_cookies)
    app.add_middleware(SecurityHeadersMiddleware, production=current.app_env == "production")
    app.add_middleware(RequestContextMiddleware)

    app.mount("/static", StaticFiles(directory="src/todo_web/static"), name="static")

    app.include_router(web_router)
    app.include_router(api_router)
```

The factory builds one app and attaches shared objects to `app.state`. Tests
call the factory with temporary settings. Production calls the same factory
with environment settings.

## Settings

<!-- verify: src/todo_web/config.py -->
```python title="src/todo_web/config.py"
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
```

`APP_ENV=production` is where cookie and proxy rules become strict. The default
is safe for local work and useless as a production secret.

## The health route

<!-- verify: src/todo_web/web/routes.py -->
```python title="src/todo_web/web/routes.py"
@router.get("/health", response_class=PlainTextResponse)
async def health() -> str:
    return "ok"
```

The health route does not touch the database. It answers whether the process is
alive. A proxy or container healthcheck can poll it.

## Run it

```console
$ uv run uvicorn todo_web:create_app --factory --reload
INFO:     Uvicorn running on http://127.0.0.1:8000
$ curl -fsS http://127.0.0.1:8000/health
ok
```

The `--factory` flag tells Uvicorn to call `create_app()` instead of looking for
a module-level `app`.

## Test without a socket

<!-- verify: tests/test_security.py -->
```python title="tests/test_security.py"
async def test_request_id_header(client) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-request-id"]
```

The client uses `httpx.AsyncClient` with `ASGITransport`. It talks to the app in
process, so tests are fast and do not need a port.

```console
$ uv run pytest tests/test_security.py -q
...                                                                      [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Add the FastAPI app factory and health route"
```

Next, the server renders HTML from Python components.

## Why a factory

A module-level app is created at import time. That makes it hard to give a test
a temporary database or a different secret. A factory takes settings and
returns a fresh app. Each test gets its own state, and production gets the
environment it was started with.

The factory also keeps the startup order visible: settings, database, security,
mailer, routes.

## Check yourself

Create a second app factory in a test with a different secret and database.
Both apps should run in the same process without sharing state. If they share a
global engine, the factory is leaking.

Next: [HTML from Python](/learn-py-web/part-3/html-from-python/).
