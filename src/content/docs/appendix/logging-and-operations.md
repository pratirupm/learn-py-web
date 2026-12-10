---
title: Logging and operations
description: One JSON line per request, a health route, and a deploy you can reverse.
---

The app is small enough for one process and one database. The operations rules
are still real.

## Logs

Set `LOG_FORMAT=json` in production. Each request emits one line with
`request_id`, `method`, `path`, `status`, and `duration_ms`. The request id is
also on the error page. The app never logs passwords, session tokens, CSRF
tokens, or request bodies.

## Health

```console
$ curl -fsS https://todo.example.com/health
ok
```

The route does not touch the database. It proves the process answers. A deeper
readiness check can query the database if your proxy needs it.

## Start and stop

Uvicorn runs in the container. Send `SIGTERM` or use `podman stop`; Uvicorn stops
accepting connections and finishes in-flight requests.

## Upgrade

```console
$ ./backup.sh backups
$ podman run --rm --env-file .env --volume todo-web_todo-data:/data \
    ghcr.io/OWNER/todo-web:v1.1.0 alembic upgrade head
$ TODO_IMAGE=ghcr.io/OWNER/todo-web:v1.1.0 podman-compose -f compose.yaml up -d
$ curl -fsS https://todo.example.com/health
```

Back up first. Migrate in a separate job. Start the new image. Check health. If it
fails, deploy the previous tag and restore the backup.

## Backups

Use SQLite's backup API, not a plain file copy. Keep copies off the host. Rehearse
a restore before you need one.

Part 8 has the full deploy, CI/CD, and backup chapters.

Next: [HTTP status codes](/learn-py-web/appendix/http-status-codes/).
