# todo-web

A server-rendered todo app in Python, built one test at a time. Flask, htpy,
Pydantic, SQLAlchemy, PugSQL, SQLite, Bootstrap 5, and a local theme. No
template files and no JavaScript required.

## Run

```console
$ uv sync
$ uv run python -m todo_web
# http://127.0.0.1:3000
```

Use a fresh database file if you have an older `todos.db`: the `todos` table
now has a `category` column.

Environment:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_PATH` | `todos.db` | SQLite file |
| `PORT` | `3000` | waitress port |
| `SECRET_KEY` | development value | signing key |
| `BASE_URL` | `http://127.0.0.1:3000` | public URL |
| `SECURE_COOKIES` | `false` | set true on HTTPS |
| `LOG_LEVEL` | `INFO` | log level |
| `LOG_FORMAT` | `text` | `text` or `json` |

## Test

```console
$ uv run pytest
$ uv run pytest --cov --cov-fail-under=90
```

## Routes

| Method | Path | Behavior |
|---|---|---|
| GET | `/health` | `ok` |
| GET | `/` | list; `?filter=all\|active\|done` |
| POST | `/todos` | create; `303` or `422` |
| POST | `/todos/{id}/toggle` | flip done; `303` or `404` |
| GET | `/todos/{id}/delete` | delete confirmation; `404` if missing |
| POST | `/todos/{id}/delete` | delete after confirmation; `303` or `404` |
| GET | `/todos/{id}/edit` | edit form; `404` if missing |
| POST | `/todos/{id}` | update; `303`, `422`, or `404` |

## Checks

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```
