# Testing

The app has four test layers and three quality gates. A failure should point at
the layer that broke.

## Layers

| Layer | Question | Files |
|---|---|---|
| unit | does the rule work? | `test_domain.py`, `test_forms.py`, `test_models.py` |
| database | does the SQL work? | `test_db.py` |
| router | does Flask wire it? | `test_router.py` |
| end-to-end | does the process work? | `test_e2e.py` |
| security | can it be abused? | `test_auth.py`, `test_security.py` |

## Commands

```console
$ uv run pytest
$ uv run pytest --cov --cov-fail-under=90
$ uv run pytest -k title
$ uv run pytest tests/test_router.py -x
```

The single-user app has 42 tests and 93% branch coverage. The authenticated app
has 60 tests and 93% branch coverage. The exact counts are recorded in
`VERIFICATION.md`.

## Fixtures

| Fixture | Provides |
|---|---|
| `settings` | a temporary database and a test secret |
| `app` | a fresh app, closed after the test |
| `client` | Flask's test client |
| `db` | the app's database |
| `clock` | a fake clock; `advance(seconds)` |
| `hasher` | fast Argon2 parameters |
| `mailer` | a recording mailer |
| `live` | a threaded server on port 0 |

The auth harness also provides `signup`, `login`, `auth_client`, `get_csrf`,
`csrf_token`, `post_form`, and `reset_token_from_mail`.

## Determinism

- No `sleep` for rate limits, sessions, or resets; use the fake clock.
- Temp database per test; dispose the engine in teardown.
- Live server on port 0; wait for `/health`, not a fixed delay.
- Fast Argon2 in tests; production keeps the defaults.
- No retries around assertions; retry only server readiness.

## What is covered

- Title trimming, empty rejection, the 200-character limit, and Unicode.
- Row-to-model conversion and the frozen model contract.
- Form validation and query-string validation.
- PugSQL create, list, count, get, toggle, delete, update, and missing rows.
- Health, index, create, 422 drafts, toggle, delete, filters, edit, 404, 405.
- Live socket, restart persistence, 20 concurrent writes, escaping.
- Signup, duplicate signup, weak password, email normalization, CSRF.
- Login, generic failure, rate limit, session rotation, logout, expiry.
- Forgot/reset, single-use tokens, expiry, session invalidation.
- Two-user isolation for list, toggle, delete, and edit.
- Security headers, HSTS/secure-cookie settings, 413, SQL injection, XSS.
- Query count and index use.

## Checkpoints

```console
$ bun run checkpoints
```

The runner generates 34 small snapshots (11 foundation, 14 single-user, 9 auth),
runs 28 prior-step probes, and runs the full auth suite at `a08`. A new probe
must fail on the previous snapshot and pass on its own.

## Fault injection

The suite covers duplicate email (`IntegrityError`), a missing row, invalid
settings, a mailer with no message, an oversized body, and an unexpected 500.
The 500 test asserts a generic body, a request id, and a log line without the
secret detail.
