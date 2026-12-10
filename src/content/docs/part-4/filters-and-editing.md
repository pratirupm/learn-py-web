---
title: Filters and editing
description: Add one query for all three filters and a form for changing a task.
---

There are three views of the list: all, active, and done. One query and one
count row serve all three.

## New words

| Word | Meaning |
| --- | --- |
| filter | a rule that chooses which rows to show |
| aggregate | a query that summarizes rows, such as COUNT and SUM |
| query parameter | a value after `?` in the URL |

## The filter model

<!-- verify: src/todo_web/models.py -->
```python title="src/todo_web/models.py"
class TaskFilter(StrEnum):
    all = "all"
    active = "active"
    done = "done"
```

A `StrEnum` compares equal to its string value, so `TaskFilter.all == "all"` is
true and the route can pass it straight to the query.

## One query, three filters

<!-- verify: src/todo_web/queries/tasks.sql -->
```sql title="src/todo_web/queries/tasks.sql"
-- :name list_tasks :many
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE user_id = :user_id
  AND (:done IS NULL OR done = :done)
ORDER BY id DESC;
```

When `done` is `None`, every row matches. When it is `0`, only active tasks
match. When it is `1`, only done tasks match.

## Counts in one row

<!-- verify: src/todo_web/queries/tasks.sql -->
```sql title="src/todo_web/queries/tasks.sql"
-- :name task_counts :one
SELECT COUNT(*) AS total,
       COALESCE(SUM(done = 0), 0) AS active,
       COALESCE(SUM(done = 1), 0) AS done
FROM tasks
WHERE user_id = :user_id;
```

`SUM(done = 0)` counts the rows where the expression is true. `COALESCE` turns
`NULL` into zero when the list is empty.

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

## Editing

An edit is a normal form POST. The update query uses the owner and the task id.
The returning row is the new state.

<!-- verify: src/todo_web/services/tasks.py -->
```python title="src/todo_web/services/tasks.py"
async def update_task(
    session: AsyncSession,
    *,
    user_id: int,
    task_id: int,
    title: str,
    category: str = "",
) -> Task:
    title = clean_title(title)
    category = clean_category(category)
    row = await QUERIES["update_task"].execute(
        session, task_id=task_id, user_id=user_id, title=title, category=category
    )
    if row is None:
        raise NotFound("Task not found.")
    await session.commit()
    return _task(row)
```

The title and category are cleaned before the query. The database never sees a
blank title or an unknown category.

## Save this step

```console
$ git add .
$ git commit -m "Filter and edit tasks"
```

Next, test the app from the outside, through a real server.

## The counts query

The three filter tabs show counts. The page could run three `COUNT` queries, or
it could read the list and count in Python. The app uses one aggregate row
because the database already has the rows and the query is cheaper.

The counts and the list share the owner condition. A change to the owner rule
must update both queries, and the ownership test catches a missed one.

## Check yourself

Create two tasks, tick one done, and request each filter. The counts and the
rows must agree. Then add a third task and check the counts again without
reloading the whole page by hand.

Next: [From the outside](/learn-py-web/part-4/from-the-outside/).
