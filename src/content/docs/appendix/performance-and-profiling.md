---
title: Performance and profiling
description: Query counts, indexes, load tests, and the numbers worth recording.
---

Performance work starts with a measurement and ends with a repeatable number.
The app is small, but the habits scale: count queries, use indexes, set a
budget, and profile before changing code.

## Budgets

| Behavior | Local budget |
|---|---|
| `GET /health` p95 | 10 ms |
| `GET /tasks` with 1,000 tasks p95 | 500 ms |
| `POST /tasks` p95 | 100 ms |
| Login p95 | 1 s (Argon2) |
| Index page queries | 2 |
| Filter query | uses `tasks_user_id_done` |

Record the machine and the command with the number. A budget without context is
a rumor.

## Count queries

SQLAlchemy emits an event before each statement. The app's test listens on the
sync engine behind the async engine:

```python
from sqlalchemy import event

statements: list[str] = []

def record(conn, cursor, statement, parameters, context, executemany) -> None:
    statements.append(statement)

event.listen(app.state.db.engine.sync_engine, "before_cursor_execute", record)
```

The list page uses one query for the rows and one for the count row. A query per
row is the N+1 problem.

```python title="tests/test_performance.py"
async def test_index_page_uses_two_queries(app, db_session, user) -> None:
    ...
    assert len(statements) == 2
```

## Read the query plan

```console
$ python - <<'PY'
import sqlite3
conn = sqlite3.connect("todos.db")
print(conn.execute("EXPLAIN QUERY PLAN SELECT id FROM tasks WHERE user_id = 1 AND done = 0").fetchall())
PY
```

The output should mention `tasks_user_id_done`. If it says `SCAN tasks`, the index
is missing or the condition does not match it. Add an index for the columns in
the `WHERE` clause, not for every column.

## Load test

```console
$ hey -n 1000 -c 20 http://127.0.0.1:8000/health
$ hey -n 200 -c 20 http://127.0.0.1:8000/tasks
$ hey -n 200 -c 20 -H "Authorization: Bearer ..." http://127.0.0.1:8000/api/v1/tasks
```

For signed-in pages, use a small `httpx` script that keeps the session cookie
and a CSRF token. Record p50, p95, and p99. Do not tune against one request.

## Profile

`py-spy` can sample a running process without changing it:

```console
$ uvx py-spy top --pid 12345
```

`cProfile` is useful for a single code path:

```console
$ uv run python -m cProfile -s cumulative -m todo_web
```

Read the cumulative time, then the call count. A high call count in a small
function often points at a loop that should move into SQL.

## What not to optimize

- Argon2 is expensive on purpose. Keep it.
- Pydantic validation at the boundary is cheap compared with a database round
  trip.
- Do not add pagination before the list needs it.
- Do not remove CSRF, escaping, or authorization to save milliseconds.
