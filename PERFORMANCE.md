# Performance

The app is small. These checks keep it honest without turning every page into a
benchmark.

## Budgets

| Behavior | Budget | Why |
|---|---|---|
| `GET /health` | under 10 ms | it does not touch the database |
| `GET /tasks` with 1,000 tasks | under 500 ms locally | a full server render |
| `POST /tasks` | under 100 ms locally | one insert and a redirect |
| Login | under 1 s | Argon2 dominates on purpose |
| Index page queries | 2 | one list, one count row |
| Filter query | uses `tasks_user_id_done` | the owner and filter index |

These are starting points, not universal numbers. Measure on the host that will
run the app and record the result with the machine and command.

## Query count

`tests/test_performance.py` listens to SQLAlchemy's `before_cursor_execute`
event and asserts the list and count use two statements.

```console
$ uv run pytest tests/test_performance.py -q
..                                                                       [100%]
```

## Index

Migration `0006` adds `tasks_user_id_done` on `(user_id, done)`. The performance
test runs `EXPLAIN QUERY PLAN` for the owner and filter and asserts the index is
mentioned.

```console
$ uv run pytest tests/test_performance.py::test_filter_query_uses_the_owner_index -q
.                                                                        [100%]
```

## Load test

For a running server, use `hey` or `wrk`:

```console
$ hey -n 1000 -c 20 http://127.0.0.1:8000/health
$ hey -n 200 -c 20 http://127.0.0.1:8000/tasks
```

For authenticated pages, use a small `httpx` script that keeps the session
cookie and a CSRF token. Record p50, p95, and p99 with the machine and command.

## What not to optimize

- Argon2 is deliberately expensive; rate limits protect it.
- Pydantic validation at the boundary is cheap compared with a database round
  trip.
- Do not add pagination before the list needs it.
- Do not remove CSRF, escaping, or authorization to save milliseconds.
