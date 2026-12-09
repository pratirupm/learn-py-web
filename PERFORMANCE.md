# Performance

The app is small. These budgets keep it honest without turning every page into a
benchmark.

## Budgets

| Behavior | Budget | Result |
|---|---|---|
| `GET /health` p95 | 5 ms | under 1 ms |
| `GET /` with 1,000 tasks p95 | 250 ms | 220.22 ms |
| `POST /todos` p95 | 50 ms | under 10 ms locally |
| Login p95 | 750 ms | Argon2 dominates; rate limited |
| Startup | 1 s | under 1 s |
| 20 concurrent writes | all 303, under 2 s | all 303, ~0.2 s |
| Index page queries | 3 or fewer | 2 |
| Static asset cache | 1 day | `max-age=86400` |

## How the index page was measured

The single-user reference app was seeded with 1,000 rows through SQLite's
recursive CTE, then the Flask test client fetched `/` 100 times. The result was:

```text
status 200, 1,532,625 bytes
p50 202.22 ms, p95 220.22 ms, max 222.69 ms
```

The page is intentionally a full server render. The card layout and inline icon
references make the HTML heavier than the original Pico list: about 1.5 MB for
1,000 tasks. A production deployment would add pagination or a reverse-proxy
cache before the list grows much larger. That is a “Going deeper” topic, not a
requirement for this app.

## Query count

`tests/test_performance.py` listens to SQLAlchemy's `before_cursor_execute`
event and asserts the index page uses at most three statements. The app uses two:
one list query and one aggregate count query.

## Index

The schema has `todos_done` for the filter and `todos_user_id` /
`todos_user_id_done` in the authenticated app. The test runs
`EXPLAIN QUERY PLAN` and asserts that SQLite mentions `todos_done`.

```console
$ uv run pytest tests/test_performance.py
2 passed
```

## Load test

For a running server, use `hey` or `wrk`:

```console
$ hey -n 1000 -c 20 http://127.0.0.1:3000/health
$ hey -n 200 -c 20 http://127.0.0.1:3000/
```

For authenticated pages, use a small `httpx` script that keeps the session
cookie and a CSRF token. Record p50, p95, and p99 with the machine and command.

## What not to optimize

- Argon2 is deliberately expensive; rate limits protect it.
- Pydantic validation at the boundary is cheap compared with a database round
  trip.
- Do not add pagination before the list needs it.
- Do not remove CSRF, escaping, or authorization to save milliseconds.
