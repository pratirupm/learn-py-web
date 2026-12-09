# Verification

What was actually run for this edition, and what the results were.

## Toolchain

- Python 3.14.10
- uv 0.13.13
- Flask 3.1.3
- htpy 26.5.1
- Pydantic 2.14.4
- pydantic-settings 2.16.4
- SQLAlchemy 2.0.59
- PugSQL 0.3.7
- waitress 3.0.2
- pytest 9.2.0
- ruff 0.17.6
- ty 1.3.0
- Bun 1.4.4
- Astro 7.4.14, Starlight 0.43.2

## Reference apps

Single-user (`reference/todo-web/`):

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
46 passed
Required test coverage of 90% reached. Total coverage: 93.11%
```

Authenticated (`reference/todo-web-auth/`):

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
68 passed
Required test coverage of 90% reached. Total coverage: 93.05%
```

## Checkpoints

```console
$ bun run checkpoints
28 prior-step probes, 28 checkpoint tests, and the full auth suite.
auth/a08: ok — full authenticated app: 68 tests
All checkpointed behaviors fail on the previous checkpoint and pass on their own.
```

The runner builds 34 snapshots: 11 foundation, 14 single-user, and 9 auth. The
probes cover foundation `f01–f10`, single-user `01–09, 11, 12`, and auth
`a01–a07`. `a08` runs the full authenticated suite.

## Book checks

```console
$ bun run lint
50 pages checked: 0 error(s), 32 warning(s).

$ bun run stats --strict
50 pages, 21,822 prose words, 0 outside 300–2,000.

$ bun run verify
28 code block(s) checked: 0 problem(s).

$ bun run concepts
All concept occurrences are introduced by their page (10 pages).

$ bun run check
Astro: 0 errors, 0 warnings, 0 hints
```

The 32 lint warnings are advisory: code blocks followed directly by a heading,
and a few short console blocks. They do not fail the gate.

## Build and links

```console
$ bun run build
51 page(s) built

$ bun run links
All 3,317 internal links resolve.
```

## Performance

```console
$ uv run pytest tests/test_performance.py
2 passed
```

The index page with 1,000 tasks measured p50 81.83 ms and p95 92.94 ms in a
local test-client run. The query-count test asserts two statements; the index
test asserts `todos_done` is used, and the auth test asserts the owner indexes. See `PERFORMANCE.md`.

## Visual and accessibility

The book site is built with Starlight. The app uses Pico CSS and plain forms.
The manual review covers:

- desktop at 1440×900 and phone at 390×844
- no page-level horizontal overflow; long code scrolls inside its block
- labels, focus order, `aria-current`, and `role="alert"` on errors
- the app works with JavaScript disabled
- dark and light contrast in the book theme

## Known residual risks

- Rate limiting is per process and in memory.
- Signup status is uniform; forgot-password timing can still differ because the mailer is synchronous.
- Reset tokens are redacted from app request logs; a proxy access log still needs path redaction.
- Behind a proxy, rate limits use the trusted client address only when `TRUST_PROXY=true`.
- CSRF signing depends on `SECRET_KEY`; rotation invalidates outstanding tokens.
- HSTS assumes TLS terminates at a proxy and `BASE_URL` is HTTPS.
- The app is not a substitute for a professional security audit.

## Deployment

The site is built with `bun run build` and served from a static host. The
reference apps run with waitress on `127.0.0.1`; see `OPERATIONS.md`.
