---
title: A store you can test
description: Put todos in SQLite, load named SQL with PugSQL, and test the store without a browser.
---

The web layer is still ahead. First the todo needs a place to live between
requests. SQLite is a small database that stores everything in one file. It is
part of Python's standard library, and it is enough for this app.

We will not write SQL inside Python strings. The SQL lives in `.sql` files, and
PugSQL turns each named query into a function. SQLAlchemy supplies the
connection, the transaction, and the pool.

## New words

| Word | Meaning |
|---|---|
| SQLite | a file-based relational database |
| SQLAlchemy | a database toolkit that manages connections |
| PugSQL | a library that turns named SQL files into Python functions |
| migration | a change to the database schema |
| transaction | a group of changes that succeed or fail together |
| parameter | a value passed to SQL separately from the statement |
| engine | SQLAlchemy's pool of database connections |
| pool | the set of reusable connections the engine keeps |
| PRAGMA | a SQLite setting applied to a connection |

## Add the dependencies

```console
$ uv add 'sqlalchemy==2.0.59' 'pugsql==0.3.7'
```

The versions are pinned because the book checks its code against them. A newer
patch release usually works; read the changelog before a major upgrade.

## The schema

Create `src/todo_web/sql/schema.sql`:

<!-- verify: src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    category   TEXT NOT NULL DEFAULT '',
    done       INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
```

`INTEGER PRIMARY KEY` is the row id. `NOT NULL` refuses a missing value.
`DEFAULT 0` means a new row is active unless the insert says otherwise.
`category` is optional; an empty string means the task has no badge.

## The queries

Create `src/todo_web/sql/queries/todos.sql`:

<!-- verify: src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name create_todo :insert
INSERT INTO todos (title, category, created_at)
VALUES (:title, :category, :created_at);
```

The `-- :name` comment names the function and its return kind. `:insert` returns
the new row id. `:title` is a bound parameter, never a string concatenation.

Add the list and count queries:

<!-- verify: src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name list_todos :many
SELECT id, title, category, done, created_at
FROM todos
WHERE (:done IS NULL OR done = :done)
ORDER BY id DESC;
```

`IS NULL` makes one query serve all three filters: pass `None` for all, `0` for
active, and `1` for done.

The tab counts come from one aggregate row, not three queries:

<!-- verify: src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name todo_counts :one
SELECT COUNT(*) AS total,
       COALESCE(SUM(done = 0), 0) AS active,
       COALESCE(SUM(done = 1), 0) AS done
FROM todos;
```

SQLite turns each boolean comparison into `0` or `1`, so `SUM` counts the two
states in one pass.

## The database object

`src/todo_web/db.py` owns the engine and the query module. The important parts:

<!-- no-verify: assembled from the database module -->
```python title="src/todo_web/db.py"
class Database:
    def __init__(self, path: Path | str) -> None:
        database_path = Path(path)
        self.engine = create_engine(
            f"sqlite:///{database_path.as_posix()}",
            connect_args={"check_same_thread": False, "timeout": 5},
        )
        _configure_sqlite(self.engine)
        initialize_schema(self.engine)

        module = pugsql.module(str(QUERY_DIR))
        module.setengine(self.engine)
        self.queries: Queries = cast(Queries, module)

    def close(self) -> None:
        self.engine.dispose()
```

The engine is the pool of connections. `check_same_thread=False` lets the
pool hand a connection to a request thread. The PRAGMA listener turns on foreign
keys, WAL, and a five-second busy timeout. The schema runs once at startup.
`initialize_schema`, `_configure_sqlite`, and `QUERY_DIR` are defined in the same
file; the block above shows the parts that matter for the test.

## The behavior

A store can create a todo, list it, and count it. Write the test against a
temporary database:

```python title="tests/test_db.py"
from todo_web.db import Database


def test_create_and_list(tmp_path) -> None:
    database = Database(tmp_path / "todos.db")
    try:
        todo_id = database.queries.create_todo(
            title="buy milk", category="", created_at=1
        )
        rows = list(database.queries.list_todos(done=None))

        assert todo_id == 1
        assert [row["title"] for row in rows] == ["buy milk"]
        assert database.queries.count_todos(done=None) == 1
    finally:
        database.close()
```

Run it:

```console
$ uv run pytest tests/test_db.py
1 passed in 0.02s
```

The test uses a file under pytest's temporary folder. It never touches the
developer's database.

## PugSQL return kinds

| Marker | Returns |
|---|---|
| `:one` | one dictionary, or `None` |
| `:many` | a generator of dictionaries |
| `:insert` | the new row id |
| `:affected` | the number of changed rows |
| `:scalar` | the first value of the first row |

The `:affected` count is how the delete and toggle routes know a row existed.
A return of `0` becomes a `404` later.

## If something went wrong

**`NoConnectionError`**: `setengine` was not called, or the module was created
before the engine.

**`sqlite3.OperationalError: no such table: todos`**: the schema did not run.
Check the path and the `CREATE TABLE` statement.

**`database is locked`**: another writer holds the database. WAL and the busy
timeout help; keep transactions short.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/db.py src/todo_web/sql tests/test_db.py
$ git commit -m "Store todos in SQLite"
```

Next, a server makes the store reachable from a browser.

Next: [a server that answers](/learn-py-web/part-3/a-server-that-answers/).
