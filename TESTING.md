# Testing

The app has layers because the app has layers. A failure should point at the
layer that broke.

## Layers

| Layer | Question | Files |
|---|---|---|
| service | does the rule work? | `test_tasks_service.py`, `test_loader.py` |
| web | does the HTML route work? | `test_web_tasks.py`, `test_web_auth.py` |
| API | does the JSON route work? | `test_api_tasks.py` |
| migration | does old data survive? | `test_migrations.py` |
| security | is the control present? | `test_security.py`, `test_tokens_web.py` |
| cross-interface | do both adapters share state? | `test_cross_interface.py` |
| performance | does the query count hold? | `test_performance.py` |

## Commands

```console
$ uv run pytest
$ uv run pytest --cov --cov-fail-under=90
$ uv run pytest tests/test_api_tasks.py -q
$ uv run pytest -k ownership
```

The suite has 61 tests and 91% branch coverage. The exact count is recorded in
`VERIFICATION.md`.

## Fixtures

| Fixture | Provides |
|---|---|
| `migrated_template` | one database with every migration applied |
| `db_path` | a copy of the template for one test |
| `settings` | test settings, a temporary database, low Argon2 cost |
| `app` | a fresh FastAPI app, closed after the test |
| `client` | `httpx.AsyncClient` with `ASGITransport` |
| `db_session` | one async session |
| `user` | a signed-up account |
| `auth_client` | a client with a session cookie and a CSRF token |
| `api_token` | a bearer token for the same user |
| `api_client` | a client with the bearer token |
| `mailer` | a recording fake mailer |

The template is copied, not shared. Tests cannot see each other's rows.

## Why async fixtures

FastAPI, SQLAlchemy, and the tests use one async style. `asyncio_mode = "auto"`
means an `async def test_...` needs no decorator. The client talks to the app in
process, so there is no port and no race with a server startup.

## What is covered

- Task creation, trimming, empty rejection, the 200-character limit.
- Filters, counts, ownership, update, toggle, and delete.
- Service, loader, web, API, and migration behavior.
- Signup, login, logout, sessions, CSRF, reset, and rate limits.
- API tokens, scopes, revocation, 401, 403, 404, and 422.
- Cross-interface create/read in both directions.
- Security headers, request ids, and the two-query index page.

## Checkpoints

The behavior snapshots live in `reference/checkpoints/`. Each snapshot has
`src/checkpoint.py` and `tests/test_step.py`. The runner runs the new test with
`PYTHONPATH` pointing at the previous snapshot (it must fail), then at its own
snapshot (it must pass).

```console
$ bun run checkpoints
11 checkpoint(s), 0 failure(s).
```

The page-to-snapshot mapping lives in
`reference/checkpoints/source/map.json`. `scripts/verify.ts` reads each page's
source snapshot, not the final app. Running `bun run source-checkpoints` fails
if a snapshot is missing or stale.

## The live check

The in-process client skips the network and the container entry point. The
deploy chapters add a live `curl` check against Caddy and a container health
check. Keep both: fast tests for the inner loop, a live check before a deploy.

## Fault injection

The suite covers duplicate email (`IntegrityError`), a missing row, a weak
password, a forged CSRF token, an expired token, and an unexpected 500. The 500
test asserts a generic body, a request id, and a log line without the secret
detail.
