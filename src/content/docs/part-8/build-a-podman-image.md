---
title: Build a Podman image
description: Use a multi-stage Containerfile, a non-root user, and a healthcheck.
---

The image contains the app and its virtual environment. It does not contain the
source checkout or a development shell.

## New words

| Word | Meaning |
| --- | --- |
| image | a read-only filesystem and metadata used to start a container |
| container | one running instance of an image |
| multi-stage build | using one image to build and a smaller image to run |
| non-root | the process runs as an unprivileged user |

## The Containerfile

<!-- verify: deploy/Containerfile -->
```dockerfile title="deploy/Containerfile"
FROM python:3.14-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/
WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --locked --no-dev

FROM python:3.14-slim AS runtime

RUN useradd --create-home --uid 10001 app
WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/src /app/src
COPY alembic.ini ./
COPY migrations ./migrations

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_ENV=production \
    DATABASE_PATH=/data/todos.db \
    LOG_FORMAT=json \
    SECURE_COOKIES=true \
    TRUST_PROXY=true

RUN mkdir -p /data && chown app:app /data
USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"

CMD ["uvicorn", "todo_web:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
```

The builder installs the locked dependencies. The runtime copies only the
virtual environment and the app. The process runs as `app`, not root.

## Build and run

```console
$ podman build --format docker -f deploy/Containerfile -t localhost/todo-web:test .
...
Successfully tagged localhost/todo-web:test
$ podman volume create todo-test-data
$ podman run --rm --volume todo-test-data:/data \
    --env APP_ENV=development \
    --env SECRET_KEY=test-secret-key-at-least-32-bytes \
    --env BASE_URL=http://127.0.0.1:8080 \
    --env SECURE_COOKIES=false \
    localhost/todo-web:test alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, Create tasks.
...
$ podman run -d --name todo-test -p 8080:8000 \
    --volume todo-test-data:/data \
    --env APP_ENV=development \
    --env SECRET_KEY=test-secret-key-at-least-32-bytes \
    --env BASE_URL=http://127.0.0.1:8080 \
    --env SECURE_COOKIES=false \
    localhost/todo-web:test
$ curl -fsS http://127.0.0.1:8080/health
ok
```

The `--format docker` flag matters on Podman: the OCI image format ignores
`HEALTHCHECK`. Compose also gets an explicit healthcheck, so either path works.

## Stop and clean up

```console
$ podman stop todo-test
$ podman volume rm todo-test-data
```

## Save this step

```console
$ git add deploy/Containerfile
$ git commit -m "Build a production Podman image"
```

Next, run the app and Caddy together.

## Why non-root

A process that runs as root inside the container has more power than it needs.
If the app is compromised, the attacker gets a smaller surface as `app`. The
image also sets a fixed UID, so the volume permissions are predictable.

The one-off migration container uses root only to read and write the backup
volume. The app container stays unprivileged.

The image does not include the tests or the deploy scripts. The migration files are included because the deploy job runs them from the same image. Keep the runtime image small and the build reproducible.

The base image tag is pinned to a Python minor version, not `latest`. A rebuild gets the same interpreter line, and a Python upgrade is a deliberate change. The uv image is pinned too.

The `COPY` order puts the dependency files before the source. A source change does not reinstall every package unless the lockfile changed.

The image is a build artifact. Tag it with a version; do not deploy a moving `latest` tag.

Next: [Compose the stack](/learn-py-web/part-8/compose-the-stack/).
