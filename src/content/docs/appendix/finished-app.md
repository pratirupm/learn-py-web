---
title: The finished app
description: The one-app layout, the layers, and the commands that prove it works.
---

The finished project is one FastAPI app with two front doors and one service
layer.

## The layout

```text
reference/todo-web/
  pyproject.toml
  alembic.ini
  migrations/versions/
  src/todo_web/
    __init__.py          app factory
    __main__.py          uvicorn entry point
    config.py            pydantic-settings
    db.py                async engine and sessions
    models.py            Pydantic domain models
    errors.py            domain exceptions
    log.py               request ids and JSON logs
    security.py          CSRF, headers, rate limits, token hashing
    queries/             .sql files and the loader
    services/            tasks, auth, sessions, tokens, mailer
    web/                 htpy routes and components
    api/                 JSON routes and schemas
  tests/                 service, web, API, migration, security
  deploy/                Containerfile, Compose, Caddy, scripts
  .github/workflows/     checks, image, deploy
```

## The layers

```text
web router (HTML) ─┐
                   ├─> services/* ─> queries/*.sql ─> async DB
api router (JSON) ─┘
```

The web route renders `Task` models. The API route serializes the same models.
Neither route writes SQL.

## Run it

```console
$ cd reference/todo-web
$ uv sync --locked
$ uv run alembic upgrade head
$ uv run uvicorn todo_web:create_app --factory --reload
```

Open <http://127.0.0.1:8000/signup>, create an account, and add a task. The API
docs are at <http://127.0.0.1:8000/api/docs>.

## Check it

```console
$ uv run ruff format --check
$ uv run ruff check
$ uv run ty check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```

The test suite covers the service rules once and each adapter separately. The
cross-interface tests prove that a task created in the MPA appears in the API
and the reverse.

## Ship it

```console
$ podman build --format docker -f deploy/Containerfile -t localhost/todo-web:test .
$ cd deploy && podman-compose -f compose.yaml up -d
$ podman exec todo-web_app_1 alembic upgrade head
$ curl -k -fsS https://localhost:8443/health
ok
```

Part 8 walks through the deploy, the GitHub Actions pipeline, and the backup
drill.

Next: [the security review](/learn-py-web/part-6/a-security-review/).
