# Verification

What was actually run for this edition, and what the results were.

## Toolchain

- Python 3.14.10
- uv 0.13.10
- FastAPI, SQLAlchemy 2.x async, Alembic, Pydantic 2.x
- httpx, pytest, pytest-asyncio, pytest-cov
- ruff 0.17.x, ty 1.3.x
- Podman 6.1.3, podman-compose 1.6.0
- Bun 1.3.x, Astro 7.x, Starlight 0.43.x

## Reference app

From `reference/todo-web/`:

```console
$ uv sync --locked
$ uv run ruff format --check
51 files already formatted
$ uv run ruff check
All checks passed!
$ uv run ty check
All checks passed!
$ uv run pytest --cov --cov-fail-under=90
61 passed
Required test coverage of 90% reached. Total coverage: 91.40%
$ uv audit
Found no known vulnerabilities and no adverse project statuses in 50 packages
```

The suite covers the service rules, the MPA, the JSON API, migrations, sessions,
CSRF, API tokens, security headers, the query budget, and the two-interface
tests.

The app checks also run the deployment shape:

```console
$ bun run app:migrate-check
2 passed
$ bun run app:container-check
container health: ok
$ bun run app:backup-check
backup contains the task
$ bun run app:compose-check
compose health: ok
```

## Cross-interface smoke test

The MPA and API were also checked against a running Uvicorn server:

```console
$ curl -s http://127.0.0.1:8000/api/v1/tasks -H "Authorization: Bearer ..."
[{"id":1,"title":"Buy milk","category":"","done":false,"created_at":1796872714}]
$ curl -s -o /dev/null -w '%{http_code}' -X POST http://127.0.0.1:8000/api/v1/tasks \
    -H "Authorization: Bearer ..." -H 'Content-Type: application/json' \
    -d '{"title":"from the API","category":"work"}'
201
```

The same task then appeared at `/tasks` in the browser. The web and API share
one database and one service layer.

## Book checks

From the repository root:

```console
$ bun run lint
64 pages checked: 0 error(s), 40 warning(s)

$ bun run stats --strict
64 pages, 21,628 prose words, 0 outside 300–2,000.

$ bun run source-checkpoints
31 source snapshot(s), 0 problem(s).

$ bun run verify
89 code block(s) checked: 0 problem(s).

$ bun run checkpoints
ok   p2-01-title: fails on p2-00-start, passes on itself
...
11 checkpoint(s), 0 failure(s).

$ bun run concepts
All concept occurrences are introduced by their page.

$ bun run build
65 page(s) built

$ bun run links
All 5069 internal links resolve.
```

The 40 lint warnings are the existing code-followup notes and a few long code
blocks. They are not errors.

## Container

```console
$ podman build --format docker -f deploy/Containerfile -t localhost/todo-web:test .
Successfully tagged localhost/todo-web:test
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

The image runs as the `app` user. The migration was applied in a one-off
container before the app started.

## Compose and Caddy

```console
$ cd deploy
$ podman-compose -f compose.yaml up -d
$ podman exec todo-web_app_1 alembic upgrade head
$ curl -k -fsS https://localhost:8443/health
ok
$ curl -k -sI https://localhost:8443/login | grep -i strict-transport
strict-transport-security: max-age=31536000; includeSubDomains
```

The local Caddy instance uses its internal CA. On a real domain it obtains a
public certificate.

## Backup and restore

```console
$ TODO_IMAGE=localhost/todo-web:test TODO_VOLUME=todo-web_todo-data ./backup.sh backups
wrote /backup/todos-20261210T025655Z.db
$ TODO_IMAGE=localhost/todo-web:test TODO_VOLUME=todo-web_todo-data ./restore.sh backups/todos-20261210T025655Z.db
restored /data/todos.db
$ curl -k -fsS https://localhost:8443/health
ok
$ bun run app:compose-check
compose health: ok
caddy reset log: redacted
```

## CI/CD

The book repository has two active workflows:

- `.github/workflows/deploy.yml` checks the reference app and the book, then
  publishes the book to GitHub Pages.
- `.github/workflows/app-checks.yml` runs format, ruff, ty, tests, coverage, and
  audit for the reference app.

The app image and deploy workflows are teaching examples, not active book
pipelines:

- `reference/todo-web/deploy/github/app-checks.yml`
- `reference/todo-web/deploy/github/app-image.yml`
- `reference/todo-web/deploy/github/app-deploy.yml`

A reader copies them into their own `todo-web` repository. The image example
was run successfully on the v2 branch before it was moved out of the active
workflow directory (run 48464797043). The app SSH deploy needs the reader's own
server and repository secrets.
