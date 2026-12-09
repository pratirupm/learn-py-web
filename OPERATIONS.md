# Operations

This is a runbook for a small single-process deployment. The app is a teaching
project, but the commands are real.

## Environment

| Variable | Meaning |
|---|---|
| `DATABASE_PATH` | path to the SQLite file |
| `PORT` | waitress port |
| `SECRET_KEY` | signing key; at least 32 characters in production |
| `BASE_URL` | public URL used in reset links |
| `SECURE_COOKIES` | `true` when TLS terminates in front; required in production |
| `TRUST_PROXY` | `true` only behind a proxy that overwrites `X-Forwarded-For` |
| `APP_ENV` | `development` or `production` |

Set secrets in the service environment or a root-owned environment file. Do not
commit `.env`.

## Start

```console
$ cd reference/todo-web-auth
$ uv sync --locked
$ APP_ENV=production SECRET_KEY=... BASE_URL=https://example.com \
    SECURE_COOKIES=true TRUST_PROXY=true DATABASE_PATH=/var/lib/todo/todos.db \
    uv run python -m todo_web
```

Waitress listens on `127.0.0.1:3000` with four threads. Put a reverse proxy in
front for TLS. The app serves its own CSS from `/static`.

## Stop

Send `SIGTERM` or press `Ctrl+C`. Waitress stops accepting connections and
finishes in-flight requests. The database engine is closed when the process
exits.

## Health

```console
$ curl -fsS http://127.0.0.1:3000/health
ok
```

A container or proxy can poll this route. It does not touch the database.

## Logs

- Development: readable text on stderr.
- Production: one line per event, no request bodies, no passwords, no tokens.
- Errors include a request id; the 500 page shows the same id.
- Rotate logs with journald or logrotate. The app does not rotate files.

## Backups

Use SQLite's backup command, not a plain copy while the app is writing:

```console
$ sqlite3 /var/lib/todo/todos.db \
    ".backup '/var/backups/todo-$(date +%F).db'"
```

Keep more than one day, store backups off the host, and test a restore.

## Restore

Stop the app, move the current file aside, copy the backup into place, and start
the app. Check `/health`, then log in and read a task.

## Upgrade

```console
$ uv sync --locked
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```

Restart the service. The schema uses `CREATE TABLE IF NOT EXISTS`; a production
schema change should use a migration tool.

## Database size and WAL

The `-wal` and `-shm` files belong to SQLite. Do not delete them while the app
is running. A checkpoint happens as part of normal operation; the backup
command includes the current state.

## Multiple workers

SQLite allows one writer. The app is designed for one process with threads. If
you need several processes, move to Postgres and move the rate limiter to a
shared store. Do not run several writers against one SQLite file and hope.

## Common failures

| Symptom | Check |
|---|---|
| `Address already in use` | another process holds the port |
| `unable to open database file` | directory permissions and `DATABASE_PATH` |
| `database is locked` | long transaction or too many writers |
| secure cookie missing | `SECURE_COOKIES` with an HTTP URL |
| HSTS on localhost | `BASE_URL`/`SECURE_COOKIES` says HTTPS; use HTTP locally |
| reset link points to localhost | `BASE_URL` is not the public URL |
