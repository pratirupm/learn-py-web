---
title: Your tasks
description: Put the owner in every query and test two users against each other.
---

Authorization is not a check in the route. It is a condition in the query.

## The rule

Every task query carries `user_id`:

<!-- verify: src/todo_web/queries/tasks.sql -->
```sql title="src/todo_web/queries/tasks.sql"
-- :name get_task :one
SELECT id, user_id, title, category, done, created_at
FROM tasks
WHERE id = :task_id AND user_id = :user_id;
```

If the id belongs to another user, the query returns nothing. The service raises
`NotFound`, and the response is 404. The app does not reveal that the task
exists.

## The test

<!-- verify: tests/test_tasks_service.py -->
```python title="tests/test_tasks_service.py"
async def test_ownership_is_enforced(db_session, user, app) -> None:
    other = await app.state.auth.signup(
        db_session, email="grace@example.com", password="correct horse battery staple"
    )
    task = await service.create_task(db_session, user_id=user.id, title="private")
    with pytest.raises(NotFound):
        await service.get_task(db_session, user_id=other.id, task_id=task.id)
    with pytest.raises(NotFound):
        await service.toggle_task(db_session, user_id=other.id, task_id=task.id)
```

The second user knows the id and still cannot read or change the task. That is
the behavior the API will reuse.

## Why the database, not the route

A route check can be forgotten on a new endpoint. A query condition is harder
to forget because every query that returns a task includes it. The service test
protects the rule for both interfaces.

## One app

There is no separate auth project. The schema changed in place, the old tasks
were claimed by the first account, and the same service now takes the owner id.
That is the whole migration story.

## Run the suite

```console
$ uv run pytest
60 passed
```

## Save this step

```console
$ git add .
$ git commit -m "Enforce task ownership"
```

Next, API tokens let scripts use the same services.

## The API inherits the rule

The API calls the same service, so it gets the same owner condition. A token for
one user cannot read another user's task, even if the token has the read scope.

Scope answers "may this token read tasks at all?" Ownership answers "which
tasks?" Both checks are needed, and both have tests.

## Check yourself

Add a second read endpoint to the API and forget the owner condition. The
two-user test must fail. If it passes, the test is using the same user for both
sides.

The service test is the guard. The route should be too thin to hide the bug.

The counts query also filters by owner. Without that, the tabs would reveal how many tasks another user has, even if the list itself was empty.

Next: [API tokens and scopes](/learn-py-web/part-6/api-tokens-and-scopes/).
