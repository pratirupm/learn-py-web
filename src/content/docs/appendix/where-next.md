---
title: Where next
description: Postgres, migrations, background work, async, and the next project.
---

The app is a complete small system. The next step depends on what you want to
learn.

## Postgres

SQLite is excellent for one process and a small team. Postgres is the next step
when several processes write at once, when you need richer types, or when a
hosted database is part of the deployment. SQLAlchemy supports both. The SQL
files need small changes: placeholders, `SERIAL`, and timestamp types.

## Migrations

The auth part starts a fresh database. A production app needs a migration tool
so schema changes are versioned and reversible. Alembic is the usual companion
to SQLAlchemy. Start with one migration that adds a column, run it on a copy,
and learn the upgrade and downgrade paths before a real deploy.

## Background work

Password reset uses a console mailer. A production mailer should not block the
request. Put the message on a queue and let a worker send it. The concurrency
page's `queue.Queue` is the in-process version; a real deployment uses a durable
queue or a hosted service.

## Async

Flask is synchronous. FastAPI and Starlette are async. The same Pydantic models
and SQLAlchemy concepts carry over, but every database call needs an async
driver or a threadpool wrapper. Learn the sync version first; the async version
is clearer when the request path is already clear.

## HTMX and interactivity

The app uses plain forms. HTMX adds partial updates without a full page reload.
htpy can render the partial, and the server can return that fragment. Start
with one behavior, keep the no-JavaScript fallback, and test both paths.

## Deployment

Put a reverse proxy in front for TLS, run waitress on `127.0.0.1`, and keep the
SQLite file on a volume with backups. Set `SECURE_COOKIES=true`, a strong
`SECRET_KEY`, and a real `BASE_URL`. Watch the health route and the error log.

## Testing and security

Add property-based tests for title and email edge cases. Add mutation testing to
see whether the suite notices a changed condition. Read the OWASP Top Ten and
map each item to a control in this app. The security review page is a starting
point, not a certificate.

## Read the code

The author's reference apps are the source of truth. Clone the repository if
you want that copy:

```console
$ git clone https://github.com/pratirupm/learn-py-web
```

- `reference/todo-web/` — the single-user app.
- `reference/todo-web-auth/` — accounts and security.

Your own projects are `todo-web/` and `todo-web-auth/` in the folder you made.
Run their tests, change one behavior, and watch a test fail. That is the same
loop the book used, now with your own question.

Next: [the start of the book](/learn-py-web/start/who-this-is-for/).
