---
title: A store you can test
description: Use async sessions, transactions, and a migrated template database.
---

The app needs a database that is fast in tests and real in production. The
answer is a migrated template database copied for each test.

## New words

| Word | Meaning |
| --- | --- |
| fixture | setup and cleanup code that pytest shares with tests |
| transaction | a group of changes that succeed or fail together |
| WAL | SQLite's write-ahead log, which lets reads continue during writes |
| template database | a migrated database copied for each test |

## SQLite pragmas

<!-- verify: src/todo_web/db.py -->
```python title="src/todo_web/db.py"
def _sqlite_pragmas(dbapi_connection, _connection_record) -> None:  # type: ignore[no-untyped-def]
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.execute("PRAGMA busy_timeout = 5000")
    cursor.close()
```

Foreign keys are enforced. WAL keeps readers from blocking a writer. The busy
timeout gives a second writer time to finish instead of failing immediately.

## The test database

Running every migration for every test is slow. The suite migrates one template
database, then copies the file.

<!-- verify: tests/conftest.py -->
```python title="tests/conftest.py"
@pytest.fixture(scope="session")
def migrated_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    path = tmp_path_factory.mktemp("template") / "template.db"
    old = os.environ.get("DATABASE_PATH")
    os.environ["DATABASE_PATH"] = str(path)
    try:
        config = Config(str(APP_DIR / "alembic.ini"))
        config.set_main_option("script_location", str(APP_DIR / "migrations"))
        command.upgrade(config, "head")
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        if old is None:
            os.environ.pop("DATABASE_PATH", None)
        else:
            os.environ["DATABASE_PATH"] = old
    return path
```

Each test copies the template into its own temporary directory. A test can
create, update, and delete freely without touching another test's data.

<!-- verify: tests/conftest.py -->
```python title="tests/conftest.py"
@pytest.fixture
def db_path(tmp_path: Path, migrated_template: Path) -> Path:
    path = tmp_path / "todos.db"
    shutil.copy(migrated_template, path)
    return path
```

## One session per test

<!-- verify: tests/conftest.py -->
```python title="tests/conftest.py"
@pytest.fixture
async def db_session(app) -> AsyncIterator[object]:
    async with app.state.db.session() as session:
        yield session
```

The session is a real database session. The test closes it when the fixture
ends. There is no mock database and no fake SQL.

The harness also creates one owner:

<!-- verify: tests/conftest.py -->
```python title="tests/conftest.py"
@pytest.fixture
async def user(app, db_session) -> object:
    return await app.state.auth.signup(
        db_session, email="ada@example.com", password="correct horse battery staple"
    )
```

The fixture calls the same signup service the UI will use. The service exists
from the start; the signup page is built in Part 5.

## The behavior

The service commits writes explicitly. A failed write rolls back, and the next
test starts from the copied template.

<!-- verify: src/todo_web/services/tasks.py -->
```python title="src/todo_web/services/tasks.py"
async def delete_task(session: AsyncSession, *, user_id: int, task_id: int) -> None:
    affected = await QUERIES["delete_task"].execute(
        session, task_id=task_id, user_id=user_id
    )
    if not affected:
        raise NotFound("Task not found.")
    await session.commit()
```

The `WHERE user_id = :user_id` clause is part of the delete. A task cannot be
deleted by someone else even if they know the id.

## Run the suite

```console
$ uv run pytest
.............................................................            [100%]
61 passed
```

The count will grow as the app grows. What matters is that every test starts
from the same migrated schema.

## Save this step

```console
$ git add .
$ git commit -m "Use a migrated test database"
```

Next, the shape of the app: why web and API are two adapters over one service
layer.

## Why copy, not share

A shared test database makes test order matter. One test's task appears in the
next test's list. A copied template gives each test a known starting point, and
a failure points at that test instead of the previous one.

The copy is cheap because SQLite is one file. The migration runs once, and the
file is small in the test suite.

Next: [the shape of the app](/learn-py-web/part-2/the-shape-of-the-app/).
