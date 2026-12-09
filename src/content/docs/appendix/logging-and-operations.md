---
title: Logging and operations
description: Request ids, redaction, startup, shutdown, backups, and the runbook.
---

Logs are evidence. They answer who did what, when, and why a request failed.
They must never contain a password, a session token, a reset token, or a full
form body.

## What to log

| Event | Fields |
|---|---|
| request | method, path, status, duration, user id, request id |
| login success | user id, client address |
| login failure | client address, result |
| rate limit | action, retry-after, client address |
| CSRF failure | route, client address, user id |
| reset request | user id, result |
| reset complete | user id, result |
| unexpected error | exception, route, request id |

Email addresses are personal data. Log the user id instead. If a support process
needs the address, look it up, do not copy it into every line.

## Request ids

Generate a short id at the start of a request and put it on the response:

```python
from uuid import uuid4

g.request_id = uuid4().hex[:12]
response.headers["X-Request-ID"] = g.request_id
```

The 500 page shows the id. A person can report it; support can find the matching
log line.

## Redaction

A logging filter can mask values whose key looks sensitive:

```python
SENSITIVE = ("password", "token", "secret", "cookie", "authorization")

def redact(record):
    for key in SENSITIVE:
        if key in record.getMessage().lower():
            record.msg = "[redacted]"
            record.args = ()
    return True
```

Filtering whole messages is blunt. Never log form bodies or headers in the
first place; the filter is a second line, not the first.

## Development and production

- Development: human-readable text, `INFO`, console.
- Production: JSON lines, `INFO`, stdout or journald.
- Errors: `ERROR` with a traceback for a `500`.
- Security events: `WARNING` for a rate limit or a CSRF failure.

The app reads `LOG_LEVEL` and `LOG_FORMAT` from the settings. Keep the format
stable; a log parser is a small contract.

## Start and stop

Start with waitress:

```console
$ APP_ENV=production SECRET_KEY=... DATABASE_PATH=/var/lib/todo/todos.db \
    uv run python -m todo_web
```

Stop with `SIGTERM` or `Ctrl+C`. Waitress stops accepting new connections and
finishes in-flight requests. The database engine is closed when the process
exits.

## Backups

SQLite is one file. A file copy while the app is writing can miss a page. Use the
backup command:

```console
$ sqlite3 /var/lib/todo/todos.db ".backup '/var/backups/todo-$(date +%F).db'"
```

Run it on a schedule, keep more than one day, and test a restore. A backup you
have never restored is a hope.

## Health and readiness

`GET /health` returns `ok`. A reverse proxy or container can poll it. The route
does not touch the database; a deeper readiness check can query a small
`SELECT 1` if a deployment needs it.

## Permissions and secrets

- Run the process as a user that can read and write only the app directory.
- Keep the database file out of the repository.
- Keep `.env` out of the repository; commit `.env.example` instead.
- Back up the database with the same user that runs the app.

## A small runbook

1. Check `/health`.
2. Read the last error log line.
3. Confirm the database file exists and is writable.
4. Confirm the environment has `SECRET_KEY` and `DATABASE_PATH`.
5. If the app will not start, run it in the foreground and read the traceback.

Next: [HTTP status codes](/learn-py-web/appendix/http-status-codes/).
