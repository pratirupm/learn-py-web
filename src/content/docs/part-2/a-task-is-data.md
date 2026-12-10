---
title: A task is data
description: Give a task a Pydantic model and load named SQL queries.
---

A database row is not a Python value yet. Pydantic turns the row into a model,
and a small loader turns `.sql` files into async functions.

## New words

| Word | Meaning |
| --- | --- |
| model | a Python class that describes and validates data |
| bound parameter | a value sent separately from the SQL text |
| query loader | code that reads named SQL statements from files |
| row mapping | a database row accessed by column name |

## The model

<!-- verify: src/todo_web/models.py -->
```python title="src/todo_web/models.py"
class Task(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
```

`frozen=True` makes the value read-only. `extra="ignore"` lets a row carry
columns the model does not use. Pydantic converts SQLite's `0` and `1` into a
boolean.

## The SQL file

SQL lives in `.sql` files. Each statement starts with a name and a result mode.

<!-- verify: src/todo_web/queries/tasks.sql -->
```sql title="src/todo_web/queries/tasks.sql"
-- :name list_tasks :many
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE user_id = :user_id
  AND (:done IS NULL OR done = :done)
ORDER BY id DESC;
```

`:many` means "return every row." `:one` returns one row or `None`. `:scalar`
returns a single value. `:affected` returns the number of changed rows.

The `:done IS NULL OR done = :done` clause is one query for all three filters.
When `done` is `None`, the first branch is true and every row matches.

## The loader

<!-- verify: src/todo_web/queries/loader.py -->
```python title="src/todo_web/queries/loader.py"
@dataclass(frozen=True)
class Query:
    name: str
    mode: str
    sql: str

    async def execute(self, session: AsyncSession, **params: object) -> Any:
        result = await session.execute(text(self.sql), params)
        if self.mode == "one":
            row = result.mappings().one_or_none()
            return dict(row) if row is not None else None
        if self.mode == "many":
            return [dict(row) for row in result.mappings().all()]
        if self.mode == "scalar":
            return result.scalar_one()
        if self.mode == "affected":
            return getattr(result, "rowcount", 0)
        raise ValueError(f"Unknown query mode: {self.mode}")
```

The loader is deliberately small. It reads the files, parses the name and mode,
and sends the SQL through SQLAlchemy's `text()` with bound parameters. There is
no hidden query builder and no ORM.

## The service

<!-- verify: src/todo_web/services/tasks.py -->
```python title="src/todo_web/services/tasks.py"
async def list_tasks(
    session: AsyncSession, *, user_id: int, status: TaskFilter = TaskFilter.all
) -> list[Task]:
    done = None if status is TaskFilter.all else status is TaskFilter.done
    rows = await QUERIES["list_tasks"].execute(
        session, user_id=user_id, done=int(done) if done is not None else None
    )
    return [_task(row) for row in rows]
```

`list_tasks` is the one function the web page and the API will call. It takes a
session, an owner id, and a filter. It returns models.

## The test

<!-- verify: tests/test_tasks_service.py -->
```python title="tests/test_tasks_service.py"
async def test_filters_and_counts(db_session, user) -> None:
    first = await service.create_task(db_session, user_id=user.id, title="one")
    await service.create_task(db_session, user_id=user.id, title="two")
    await service.toggle_task(db_session, user_id=user.id, task_id=first.id)

    active = await service.list_tasks(
        db_session, user_id=user.id, status=TaskFilter.active
    )
    done = await service.list_tasks(db_session, user_id=user.id, status=TaskFilter.done)
    assert [task.title for task in active] == ["two"]
    assert [task.title for task in done] == ["one"]
    assert await service.task_counts(db_session, user_id=user.id) == (2, 1, 1)
```

Run the suite. The service, the loader, and the model agree.

## Save this step

```console
$ git add .
$ git commit -m "Model tasks and load named SQL"
```

A row is now a `Task`, and the same query will feed both interfaces.

## Why not an ORM

An ORM is a fine tool. This app uses explicit SQL because the course teaches the
database, not a mapping library. You can read the query, run it in `sqlite3`,
and see the plan. Pydantic still gives the model validation and type hints.

If a project has hundreds of related tables, an ORM may save time. Here the
queries are small and the SQL is the lesson.

## Why htpy instead of Jinja

A Jinja template is a string with a second syntax. htpy keeps HTML in Python:
the type checker can see it, a test can call it, and the same component can
render a full page or a fragment. Jinja is a good choice when a team already
has templates or designers edit them; the service layer stays the same either
way.

Next: [a store you can test](/learn-py-web/part-2/a-store-you-can-test/).
