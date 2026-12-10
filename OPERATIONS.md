# Operations

This is a runbook for the small single-host deployment in Part 8. The app is a
teaching project, but the commands are real.

## Environment

| Variable | Meaning |
|---|---|
| `DATABASE_PATH` | path to the SQLite file, `/data/todos.db` in the container |
| `PORT` | Uvicorn port, 8000 inside the container |
| `SECRET_KEY` | signing key; at least 32 random bytes in production |
| `BASE_URL` | public URL used in reset links |
| `SECURE_COOKIES` | `true` when TLS terminates in front |
| `TRUST_PROXY` | `true` only behind a proxy that overwrites `X-Forwarded-For` |
| `APP_ENV` | `development`, `test`, or `production` |
| `LOG_FORMAT` | `text` or `json` |
| `DOMAIN` | the public hostname for Caddy |

Keep secrets in `/srv/todo-web/.env`, owned by the deploy user, mode `600`. Do
not commit it.

## Start

```console
$ cd /srv/todo-web
$ ./deploy.sh ghcr.io/OWNER/todo-web:v1.0.0
```

The script backs up the database, runs `alembic upgrade head` in a one-off
container, starts the Compose stack, and checks `/health`.

## Stop

```console
$ podman-compose -f compose.yaml down
```

Uvicorn receives `SIGTERM`, stops accepting connections, and finishes in-flight
requests.

## Health

```console
$ curl -fsS https://todo.example.com/health
ok
```

Caddy is the only public process. The app container has no host port.

## Email

The app ships a console mailer. In development it logs the reset link. In
production it logs only that a reset was requested and does not send email.
Configure a real provider before relying on password reset in production.

## Logs

- Development: readable text on stderr.
- Production: one JSON line per request with a request id.
- No request bodies, passwords, session tokens, CSRF tokens, or API tokens.
- Errors include the request id shown on the 500 page.
- Caddy logs are JSON on stdout. Use `podman logs` or the host's journal.

## Migrations

```console
$ ./backup.sh backups
$ podman run --rm --env-file .env --volume todo-web_todo-data:/data \
    ghcr.io/OWNER/todo-web:v1.1.0 alembic upgrade head
$ TODO_IMAGE=ghcr.io/OWNER/todo-web:v1.1.0 podman-compose -f compose.yaml up -d
$ curl -fsS https://todo.example.com/health
```

Back up first. Migrate in a separate container. Start the new image. If health
fails, deploy the previous tag and restore the backup.

## Backups

```console
$ TODO_IMAGE=ghcr.io/OWNER/todo-web:v1.0.0 ./backup.sh /srv/backups
```

Use SQLite's backup API, not a plain file copy while the app is writing. Keep
more than one day and copy the files off the host.

## Restore

```console
$ ./restore.sh /srv/backups/todos-2026-01-01T000000Z.db
$ curl -fsS https://todo.example.com/health
```

The restore stops the app, replaces the database, and starts it again. Rehearse
this before you need it.
