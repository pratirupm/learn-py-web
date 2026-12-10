---
title: uv, pytest, and query commands
description: The commands used in the FastAPI app, with the real flags.
---

These are the commands the app uses. Run them from `reference/todo-web` or your
own project.

## uv

| Command | What it does |
|---|---|
| `uv init --package --python 3.14 todo-web` | create a project with a `src/` package |
| `uv add fastapi "uvicorn[standard]"` | add runtime dependencies |
| `uv add --dev pytest pytest-asyncio httpx` | add test tools |
| `uv sync` | install the lockfile into `.venv` |
| `uv sync --locked` | install exactly the lockfile; fail if it is stale |
| `uv run <command>` | run a command inside the project environment |

`uv.lock` records the exact versions. Commit it with `pyproject.toml`.

## Alembic

| Command | What it does |
|---|---|
| `uv run alembic upgrade head` | apply every migration |
| `uv run alembic downgrade -1` | undo the last migration |
| `uv run alembic current` | show the applied revision |
| `uv run alembic history` | list migrations |

Migrations run in a one-off container during a deploy. They do not run on app
startup.

## pytest

```console
$ uv run pytest
$ uv run pytest tests/test_api_tasks.py -q
$ uv run pytest --cov --cov-fail-under=90
```

`pytest-asyncio` runs `async def test_...` functions because
`asyncio_mode = "auto"` is set in `pyproject.toml`. The HTTP tests use
`httpx.AsyncClient` with `ASGITransport`; they do not open a port.

## The query loader

The loader reads every `*.sql` file in `src/todo_web/queries/`. Each statement
starts with a name and a mode:

```sql
-- :name list_tasks :many
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE user_id = :user_id;
```

| Mode | Returns |
|---|---|
| `:one` | one mapping or `None` |
| `:many` | a list of mappings |
| `:scalar` | one value |
| `:affected` | the number of changed rows |

Always use bound parameters. Never paste a value into the SQL string.

## Server and container

```console
$ uv run uvicorn todo_web:create_app --factory --reload
$ podman build --format docker -f deploy/Containerfile -t localhost/todo-web:test .
$ podman-compose -f deploy/compose.yaml up -d
```

The `--factory` flag calls `create_app()`. `--format docker` keeps the
`HEALTHCHECK` instruction on Podman.

Next: [Python syntax](/learn-py-web/appendix/python-syntax/).
