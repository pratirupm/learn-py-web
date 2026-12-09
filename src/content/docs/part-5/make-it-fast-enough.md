---
title: Make it fast enough
description: Count queries, use an index, cache static files, and set a budget.
---

Performance is a set of promises, not a feeling. The page should answer quickly
with a realistic amount of data, the database should use the indexes we built,
and the server should survive a small burst of writes. We measure first, then
change one thing at a time.

For this app, “fast enough” means the index page uses at most three SQL
statements, the filter query uses an index, and a local page with a thousand
tasks stays under a generous budget. The app is small; the habits are the point.

## New words

| Word | Meaning |
|---|---|
| query plan | the database's description of how it will run a query |
| index | a lookup structure that avoids a full table scan |
| N+1 | one query for a list plus one query per row |
| budget | a number a behavior must stay under |
| cache | a stored response that can be reused |
| p95 | the value below which 95 percent of requests fall |

## Count the queries

A page can be slow because it runs too many statements. The test listens to
SQLAlchemy's `before_cursor_execute` event and records each statement:

```python title="tests/test_performance.py"
from sqlalchemy import event


def test_index_page_uses_few_queries(app, client) -> None:
    engine = app.extensions["db"].engine
    statements: list[str] = []

    @event.listens_for(engine, "before_cursor_execute")
    def record(conn, cursor, statement, parameters, context, executemany) -> None:
        statements.append(statement)

    try:
        response = client.get("/")
    finally:
        event.remove(engine, "before_cursor_execute", record)

    assert response.status_code == 200
    assert len(statements) <= 3, statements
```

The index page needs one query for the list and one aggregate query for the
three tab counts. It must not run a query per task. The test asserts three or
fewer statements, which leaves room for a session lookup in the authenticated
app.

The second test asks SQLite for its plan:

```python title="tests/test_performance.py"
from sqlalchemy import text


def test_filter_query_uses_the_done_index(db) -> None:
    with db.engine.connect() as connection:
        plan = connection.execute(
            text("EXPLAIN QUERY PLAN SELECT id FROM todos WHERE done = 0")
        ).all()

    assert "todos_done" in " ".join(str(row) for row in plan)
```

Run `uv run pytest tests/test_performance.py`; two tests pass when the page reads
the rows and the count once and the filter uses the index.

## Use the index

The list filters by `done`. Add an index:

<!-- verify: src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE INDEX IF NOT EXISTS todos_done ON todos(done);
```

Ask SQLite how it plans to run the query:

```console
$ sqlite3 todos.db "EXPLAIN QUERY PLAN SELECT id FROM todos WHERE done = 0"
```

The output should mention `USING INDEX todos_done`. The test checks the same
thing through SQLAlchemy, so a schema change cannot silently drop the index.

## Set the budget

| Behavior | Budget |
|---|---|
| `GET /health` p95 | 5 ms |
| `GET /` with 1,000 tasks p95 | 250 ms |
| `POST /todos` p95 | 50 ms |
| 20 concurrent writes | all 303, under 2 s |
| Startup | under 1 s |

These are local numbers, not a promise about a shared host. Record the machine,
the command, and the result in the project's performance notes. A number without
its context is a rumor.

The card layout is heavier than a plain list: 1,000 tasks produce about 1.5 MB of
HTML and a local p95 around 220 ms. That is why the budget is 250 ms, not 100 ms.
A production app should paginate before it reaches this size.

## Cache static files

Bootstrap, the local theme, the Inter font, and the two scripts change rarely.
Let the browser keep them:

```python title="src/todo_web/__init__.py"
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400
```

Flask sends `Cache-Control: public, max-age=86400` for every static file. Dynamic
pages keep `no-store`, because they can contain a person's tasks:

```python title="src/todo_web/log.py"
def install_request_logging(app: Flask) -> None:
    @app.after_request
    def no_store(response):
        if not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
        return response
```

## A load test

Use `hey` or `wrk` against a running server:

```console
$ hey -n 1000 -c 20 http://127.0.0.1:3000/health
$ hey -n 200 -c 20 http://127.0.0.1:3000/
```

For authenticated pages, use a small Python script with `httpx` and a session
cookie. Record p50, p95, and p99. Do not tune against a single request.

## What not to optimize

Argon2 is deliberately expensive. Do not make password hashing cheap to win a
benchmark. Rate limits and a small thread pool are the right protection. Pydantic
validation at the boundary is also cheap enough; do not remove it to save a
millisecond.

## If something went wrong

**The index page uses one query per task**: the component is calling the
database while rendering. Load the rows first and pass a list to the component.

**`EXPLAIN QUERY PLAN` says `SCAN todos`**: the query does not match the index,
or the index does not exist. Check the `WHERE` clause and the schema.

**A load test shows errors**: inspect the server log before changing code. A
locked database and a slow query look similar in a chart.

## Save this step

```console
$ git add src/todo_web/sql/schema.sql src/todo_web/__init__.py tests/test_performance.py
$ git commit -m "Index the todo filters"
```

Next, run the checks, write the README, and call the single-user app done.

Next: [ship the app](/learn-py-web/part-5/ship-the-app/).
