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
| `GET /health` p95 | 5 ms |
| `GET /` with 1,000 tasks p95 | 100 ms |
| `POST /todos` p95 | 50 ms |
| Login p95 | 750 ms (Argon2) |
| Startup | 1 s |
| 20 concurrent writes | all `303`, under 2 s |

Record the machine and the command with the number. A budget without context is
a rumor.

## Count queries

SQLAlchemy emits an event before each statement:

```python
from sqlalchemy import event

statements: list[str] = []

@event.listens_for(engine, "before_cursor_execute")
def record(conn, cursor, statement, parameters, context, executemany) -> None:
    statements.append(statement)
```

A list page should use one query for the rows and one for the count. A query per
row is the N+1 problem. The test asserts three or fewer statements:

```python title="tests/test_performance.py"
from sqlalchemy import event


def test_index_page_uses_few_queries(app, client) -> None:
    engine = app.extensions["db"].engine
    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        statements.append(statement)

    try:
        client.get("/")
    finally:
        event.remove(engine, "before_cursor_execute", record)

    assert len(statements) <= 3, statements
```

## Read the query plan

```console
$ sqlite3 todos.db "EXPLAIN QUERY PLAN SELECT id FROM todos WHERE done = 0"
```

The output should mention `USING INDEX todos_done`. If it says `SCAN todos`, the
index is missing or the condition does not match it. Add an index for the
columns in the `WHERE` clause, not for every column.

## Load test

```console
$ hey -n 1000 -c 20 http://127.0.0.1:3000/health
$ hey -n 200 -c 20 http://127.0.0.1:3000/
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
  trip. Keep it.
- A single-page app does not need pagination yet. Add it when the list grows.
- Do not add a cache before you have a query plan and a budget.

## A result worth writing down

```text
Machine: 8-core laptop, local SQLite
Command: hey -n 200 -c 20 http://127.0.0.1:3000/
Result: p50 12 ms, p95 28 ms, p99 41 ms
```

The exact numbers will differ. The shape of the record is the point.

Next: [logging and operations](/learn-py-web/appendix/logging-and-operations/).
