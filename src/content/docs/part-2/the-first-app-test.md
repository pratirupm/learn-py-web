---
title: The first app test
description: Create the project, the first migration, and a database session you can test.
---

The book now builds one app. It starts as a single-user todo list and grows into
an authenticated app with a JSON API. We do not start a second project later.

That is a deliberate choice. One app means one database, one migration history,
and one place where each behavior lives.

## New words

| Word | Meaning |
| --- | --- |
| migration | a versioned change to the database schema |
| Alembic | the tool that applies migrations |
| async | code that can pause while it waits for I/O |
| engine | the object that owns database connections |
| session | one unit of work with the database |
| service | code that holds a business rule, independent of HTTP |

## Create the project

```console
$ uv init --package --vcs none --python 3.14 todo-web
$ cd todo-web
$ uv add fastapi "uvicorn[standard]" "sqlalchemy[asyncio]" aiosqlite alembic \
    pydantic-settings htpy argon2-cffi itsdangerous python-multipart email-validator
$ uv add --dev pytest pytest-asyncio pytest-cov httpx ruff ty
```

The command names the project `todo-web` and the import package `todo_web`. The
`src/` layout keeps the package separate from the tests. `--vcs none` means uv
does not create a Git repository or a `.gitignore`; we add both ourselves.

## Ignore generated files

<!-- verify: .gitignore -->
```gitignore title=".gitignore"
.venv/
__pycache__/
*.pyc
*.db
*.db-wal
*.db-shm
.coverage
htmlcov/
.pytest_cache/
.ruff_cache/

.env
backups/
```

The app will create a virtual environment, bytecode, test caches, a SQLite
database, and possibly a `.env`. None of those belong in the first commit.

## The first migration

The schema starts with a migration, not with `CREATE TABLE` hidden in Python.
Alembic owns every change from this point on.

<!-- verify: migrations/versions/0001_tasks.py -->
```python title="migrations/versions/0001_tasks.py"
def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False, server_default=""),
        sa.Column("done", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("tasks")
```

`upgrade` moves the schema forward. `downgrade` moves it back. Every migration
gets both, even when the first one is simple.

Run it:

```console
$ uv run alembic upgrade head
INFO  [alembic.runtime.migration] Running upgrade  -> 0001, Create tasks.
```

The database file now has a `tasks` table and an `alembic_version` row.

## The engine and the session

`db.py` owns one async engine. A session is created for one request or one test.

<!-- verify: src/todo_web/db.py -->
```python title="src/todo_web/db.py"
class Database:
    """Owns the async engine and creates short-lived sessions."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.engine: AsyncEngine = create_async_engine(
            f"sqlite+aiosqlite:///{path}",
            connect_args={"check_same_thread": False},
        )
        event.listen(self.engine.sync_engine, "connect", _sqlite_pragmas)
        self.session_factory = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )

    @asynccontextmanager
    async def session(self) -> AsyncGenerator[AsyncSession]:
        async with self.session_factory() as session:
            yield session

    async def dispose(self) -> None:
        await self.engine.dispose()
```

The engine is created once. The session is short-lived. That split is what
makes tests independent and requests predictable.

## The behavior

The first behavior is simple: a task can be stored and read back. The service
owns the rule; the database only stores rows.

Write the test in `tests/test_tasks_service.py`:

<!-- verify: tests/test_tasks_service.py -->
```python title="tests/test_tasks_service.py"
async def test_create_and_list_tasks(db_session, user) -> None:
    task = await service.create_task(
        db_session, user_id=user.id, title="  Buy milk  ", category="errand"
    )
    assert task.title == "Buy milk"
    assert task.category == "errand"
    assert task.done is False

    tasks = await service.list_tasks(db_session, user_id=user.id)
    assert [item.id for item in tasks] == [task.id]
```

The test harness creates an owner and signs them up. The signup page arrives in
Part 5; the fixture lets the data layer be tested now. The service takes an
owner id, and the test checks the stored value. The harness is in
`tests/conftest.py` in the reference app.

Run the suite:

```console
$ uv run pytest tests/test_tasks_service.py
...                                                                      [100%]
```

The test passes because the service and the migration agree on the same table.

## Save this step

```console
$ git init
$ git add .
$ git commit -m "Add the task schema and first service test"
```

The app has a database, a migration, and one tested behavior. Next, the task
model and the SQL that reads it.

Next: [a task is data](/learn-py-web/part-2/a-task-is-data/).
