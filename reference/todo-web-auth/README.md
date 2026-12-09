# todo-web-auth

The authenticated version of the todo app. Flask, htpy, Pydantic, SQLAlchemy,
PugSQL, SQLite, Argon2id, Bootstrap 5, and a local theme. No template files and
no JavaScript required.

## Run

```console
$ uv sync
$ DATABASE_PATH=todos-auth.db uv run python -m todo_web
# http://127.0.0.1:3000
```

Use a fresh database file. The auth schema is not the single-user schema.

Environment:

| Variable | Default | Meaning |
|---|---|---|
| `DATABASE_PATH` | `todos-auth.db` | SQLite file |
| `PORT` | `3000` | waitress port |
| `SECRET_KEY` | development value | CSRF/session signing |
| `BASE_URL` | `http://127.0.0.1:3000` | reset links |
| `SECURE_COOKIES` | `false` | must be true in production |
| `TRUST_PROXY` | `false` | trust one X-Forwarded-For hop behind a proxy |
| `LOG_LEVEL` | `INFO` | log level |
| `LOG_FORMAT` | `text` | `text` or `json` |
| `APP_ENV` | `development` | production disables the development console mailer |

In production, `SECRET_KEY` must be a random value of at least 32 characters,
`SECURE_COOKIES=true`, and `BASE_URL` must use HTTPS. Set `TRUST_PROXY=true` only
behind a proxy that overwrites `X-Forwarded-For`.

## Test

```console
$ uv run pytest
$ uv run pytest --cov --cov-fail-under=90
```

The suite covers signup, login, logout, session rotation, reset, CSRF, rate
limits, two-user isolation, security headers, SQL injection, XSS, and 413.

## Routes

| Method | Path | Behavior |
|---|---|---|
| GET | `/health` | `ok` |
| GET | `/` | the signed-in user's tasks |
| POST | `/todos` | create; `303` or `422` |
| POST | `/todos/{id}/toggle` | flip done; `303` or `404` |
| GET | `/todos/{id}/delete` | delete confirmation; `404` if missing or foreign |
| POST | `/todos/{id}/delete` | delete after confirmation; `303` or `404` |
| GET | `/todos/{id}/edit` | edit form; `404` if missing or foreign |
| POST | `/todos/{id}` | update; `303`, `422`, or `404` |
| GET/POST | `/signup` | create an account |
| GET/POST | `/login` | sign in |
| POST | `/logout` | delete the session |
| GET/POST | `/forgot-password` | request a reset link |
| GET/POST | `/reset-password/{token}` | set a new password |

## Checks

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```
