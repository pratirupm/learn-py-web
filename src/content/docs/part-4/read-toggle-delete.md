---
title: Read, toggle, delete
description: Complete the todo loop with one service function per behavior.
---

The list page can create tasks. It still needs to read one task, toggle it, edit
it, and delete it. Each behavior gets one service function.

## New words

| Word | Meaning |
| --- | --- |
| toggle | flip a boolean between true and false |
| 404 | the task does not exist or belongs to someone else |
| affected rows | the number of rows an UPDATE or DELETE changed |

## Toggle

<!-- verify: src/todo_web/queries/tasks.sql -->
```sql title="src/todo_web/queries/tasks.sql"
-- :name toggle_task :one
UPDATE tasks
SET done = 1 - done
WHERE id = :task_id AND user_id = :user_id
RETURNING id, user_id, title, category, done, created_at;
```

`1 - done` flips `0` to `1` and `1` to `0`. `RETURNING` gives the updated row
back in the same statement.

<!-- verify: src/todo_web/services/tasks.py -->
```python title="src/todo_web/services/tasks.py"
async def toggle_task(session: AsyncSession, *, user_id: int, task_id: int) -> Task:
    row = await QUERIES["toggle_task"].execute(
        session, task_id=task_id, user_id=user_id
    )
    if row is None:
        raise NotFound("Task not found.")
    await session.commit()
    return _task(row)
```

The owner is in the `WHERE` clause. A task that belongs to someone else returns
`None`, and the service raises `NotFound`.

## Delete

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

`affected` is the number of rows removed. Zero means the task was missing or not
yours. Both cases return 404.

## The test

<!-- verify: tests/test_web_tasks.py -->
```python title="tests/test_web_tasks.py"
async def test_toggle_edit_delete(auth_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="old")
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        f"/tasks/{task.id}/toggle", data={"csrf_token": token}
    )
    assert response.status_code == 303
    updated = await service.get_task(db_session, user_id=user.id, task_id=task.id)
    assert updated.done is True
```

The test checks the database after the redirect. The redirect is not the proof.

## Save this step

```console
$ git add .
$ git commit -m "Complete the todo loop"
```

Next, filters and editing give the list its shape.

## A 404 is a feature

Returning 404 for another user's task is deliberate. A 403 would confirm that
the task exists. The app gives the same response for a missing id and an id that
belongs to someone else.

The service test covers both users. The route only translates the domain error.

## Check yourself

Log in as two users. Create a task for the first, copy its id, and try to edit it
as the second. The response is 404, not 403. Then try a made-up id as the first
user. The response is also 404. The two cases must look the same.

The same rule applies to edit and delete: the owner is in the query, and a missing row is a 404. The route never loads a task and then checks the owner in Python. That would create a race between the read and the write.

Next: [Filters and editing](/learn-py-web/part-4/filters-and-editing/).
