---
title: uv, pytest, and PugSQL commands
description: The commands the book uses, with a short note on what each one changes.
---

This page is a reference, not a lesson. Run the commands from the project folder
unless the note says otherwise.

## uv

| Command | What it does |
|---|---|
| `uv init --package todo-web` | create a project and a package |
| `uv add flask` | add a runtime dependency |
| `uv add --dev pytest` | add a development dependency |
| `uv remove flask` | remove a dependency |
| `uv sync` | install the locked environment |
| `uv sync --locked` | install only if the lockfile is current |
| `uv lock` | resolve and write `uv.lock` |
| `uv lock --check` | fail if the lockfile is stale |
| `uv run python -m todo_web` | run the app in the project environment |
| `uv run pytest` | run the tests |
| `uv format` | format Python files |
| `uv format --check` | fail if formatting would change a file |
| `uv check` | type-check the project with ty |
| `uv audit` | check locked dependencies for advisories |
| `uv build` | build a wheel and a source archive |

`uv run` does not require an activated virtual environment. It uses the
project's `.venv` and installs the project if needed.

## pytest

| Command | What it does |
|---|---|
| `uv run pytest` | run every test |
| `uv run pytest tests/test_domain.py` | run one file |
| `uv run pytest -k title` | run tests whose names match |
| `uv run pytest -x` | stop at the first failure |
| `uv run pytest -q` | quieter output |
| `uv run pytest --cov` | run with coverage |
| `uv run pytest --cov-fail-under=90` | fail below the threshold |

## PugSQL

PugSQL loads every `*.sql` file in a directory. Each named statement becomes a
function. The comment above the SQL chooses the return kind:

| Marker | Returns |
|---|---|
| `:one` | one dictionary or `None` |
| `:many` | a generator of dictionaries |
| `:insert` | the new row id |
| `:affected` | the number of changed rows |
| `:scalar` | the first value of the first row |

```sql
-- :name get_todo :one
SELECT id, title, category, done, created_at
FROM todos
WHERE id = :todo_id;
```

Use bound parameters, not string formatting. PugSQL passes the SQL and the
values to SQLAlchemy separately.

## SQLite

```console
$ sqlite3 todos.db ".tables"
$ sqlite3 todos.db "EXPLAIN QUERY PLAN SELECT * FROM todos WHERE done = 0"
$ sqlite3 todos.db ".backup backup.db"
```

The app does not require the `sqlite3` command-line tool, but it is useful for
inspecting a database and taking a backup.

## Environment

| Variable | Meaning |
|---|---|
| `DATABASE_PATH` | the SQLite file |
| `PORT` | the waitress port |
| `SECRET_KEY` | the signing key for CSRF and settings |
| `BASE_URL` | the public URL used in reset links |
| `SECURE_COOKIES` | `true` on HTTPS; required in production |
| `TRUST_PROXY` | `true` only behind a trusted proxy |
| `APP_ENV` | `development` or `production` |
| `LOG_LEVEL` | `INFO`, `WARNING`, or `ERROR` |
| `LOG_FORMAT` | `text` or `json` |

Next: [Python syntax](/learn-py-web/appendix/python-syntax/).
