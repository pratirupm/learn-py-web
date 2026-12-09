---
title: The finished app
description: Routes, files, commands, and the checks that prove the app is done.
---

The finished app is a server-rendered todo list with accounts and security. It
uses Flask, htpy, Pydantic, SQLAlchemy, PugSQL, SQLite, Bootstrap 5, and a local
theme. It works with JavaScript disabled; the scripts only add a theme switch,
password reveal, and request-id copy.

<figure class="book-shot">
<a href="/learn-py-web/images/auth-index.png"><img src="/learn-py-web/images/auth-index.png" alt="The authenticated todo list" loading="lazy"></a>
<figcaption>The signed-in list. The header shows the account and a logout form.</figcaption>
</figure>

## Run it

```console
$ git clone https://github.com/pratirupm/learn-py-web
$ cd learn-py-web/reference/todo-web-auth
$ uv sync --locked
$ DATABASE_PATH=todos-auth.db uv run python -m todo_web
```

Open `http://127.0.0.1:3000`. Sign up, log in, add a task, tick it, edit it,
filter it, and delete it. The reset link prints in the terminal in development.

## Test it

```console
$ uv run pytest --cov --cov-fail-under=90
$ uv format --check
$ uv run ruff check
$ uv check
$ uv audit
```

The single-user app uses the same commands in `reference/todo-web`.

## The routes

| Method | Path | Behavior |
|---|---|---|
| GET | `/health` | `ok` |
| GET | `/` | the signed-in user's tasks |
| POST | `/todos` | create, `303` or `422` |
| POST | `/todos/{id}/toggle` | flip done, `303` or `404` |
| GET | `/todos/{id}/delete` | delete confirmation, `404` if missing or foreign |
| POST | `/todos/{id}/delete` | delete after confirmation, `303` or `404` |
| GET | `/todos/{id}/edit` | edit form, `404` if missing or foreign |
| POST | `/todos/{id}` | update, `303`, `422`, or `404` |
| GET/POST | `/signup` | create an account |
| GET/POST | `/login` | sign in |
| POST | `/logout` | delete the session |
| GET/POST | `/forgot-password` | request a reset link |
| GET/POST | `/reset-password/{token}` | set a new password |

## The files

```text
src/todo_web/
    __init__.py       app factory
    __main__.py       waitress entry point
    clock.py          injectable time source
    config.py         Pydantic settings
    domain.py         title and password rules
    models.py         Pydantic row models
    forms.py          Pydantic form models
    db.py             SQLAlchemy engine and PugSQL module
    auth.py           passwords, sessions, reset tokens
    security.py       CSRF, rate limits, headers, current user
    mailer.py         console and recording mailers
    log.py            text/JSON logging and request ids
    errors.py         AppError and handlers
    web.py            routes
    components/       htpy pages
    sql/              schema and named queries
    static/           Bootstrap, theme, Inter, and small scripts
```

## What the tests prove

- A title is trimmed, empty is rejected, and the limit is 200.
- A row becomes a frozen `Todo`; a form becomes a validated `TodoForm`.
- A valid create redirects; an invalid one re-renders with `422`.
- Toggle, delete, filter, and edit work; missing ids are `404`.
- An optional category survives create and edit; an unknown value is rejected.
- The delete link shows a confirmation page; only the `POST` deletes.
- The single-user app survives a restart and twenty concurrent writes; the
  authenticated suite covers sessions, CSRF, rate limits, and ownership.
- Signup normalizes email and hashes the password with Argon2id.
- Duplicate signup, wrong login, and unknown email are generic.
- Login sets an `HttpOnly` cookie and rotates the session.
- Logout and reset delete sessions; reset tokens are single-use and expire.
- Two users cannot see or touch each other's tasks.
- CSRF missing, forged, or empty is `403`.
- Security headers, secure-cookie settings, and rate limits are present; the CSP
  allows only local scripts, styles, and fonts.
- A script tag is escaped; a SQL payload is stored as text.

## The manual pass

Open the app on a desktop and at phone width. Add a long title, use every
filter, change a category, confirm a delete, and reload after each change.
Disable JavaScript. If the page still works, the no-script promise holds.

Next: [where next](/learn-py-web/appendix/where-next/).
