---
title: Your todos
description: Put the owner in every query and return 404 for a row that belongs to someone else.
---

Authentication answers “who are you?” Authorization answers “what may you
touch?” The app uses one rule for the second question: every todo query includes
the signed-in user's id. A row that belongs to another person does not
exist for this request.

That is stronger than a check in the view. A view can forget a branch; a query
with `user_id` cannot return the wrong row.

## New words

| Word | Meaning |
| --- | --- |
| authorization | deciding what a signed-in user may touch |
| IDOR | insecure direct object reference: using an id to reach another user's row |
| ownership | the user id stored on every todo |
| scoped query | a query that already filters by the current user |

## The schema

Every todo has an owner:

```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS todos_user_id ON todos(user_id);
CREATE INDEX IF NOT EXISTS todos_user_id_done ON todos(user_id, done);
```

The composite index serves both “all of my tasks” and “my active tasks.”

## The queries

<!-- verify: auth:src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name get_todo :one
SELECT id, user_id, title, category, done, created_at
FROM todos
WHERE id = :todo_id AND user_id = :user_id;
```

The `user_id` is part of the lookup. A foreign id returns `None`, which the route
turns into `404`. The same condition appears in toggle, delete, and update:

<!-- verify: auth:src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name toggle_todo :affected
UPDATE todos
SET done = 1 - done
WHERE id = :todo_id AND user_id = :user_id;
```

## The routes

```python title="src/todo_web/web.py"
@bp.post("/todos/<int:todo_id>/toggle")
@login_required
def toggle(todo_id: int) -> ResponseReturnValue:
    user = current_user()
    assert user is not None
    affected = get_db().queries.toggle_todo(todo_id=todo_id, user_id=user.id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)
```

`login_required` sends an anonymous visitor to the login page. The user id comes
from the session, never from the form. A `user_id` field in the form would be a
gift to an attacker.

## The behavior

Two users cannot see or touch each other's tasks:

```python title="tests/test_auth.py"
def test_two_users_cannot_see_or_touch_each_others_todos(app, client) -> None:
    auth_client(client, "ada@example.com")
    post_form(client, "/todos", {"title": "ada task"}, page="/")

    other = app.test_client()
    auth_client(other, "grace@example.com")

    assert "ada task" not in other.get("/").text
    token = get_csrf(other, "/")
    assert other.post("/todos/1/toggle", data={"csrf_token": token}).status_code == 404
    assert other.post("/todos/1/delete", data={"csrf_token": token}).status_code == 404
    assert other.get("/todos/1/edit").status_code == 404
```

Every response is the same `404` a missing row would produce. The app does not
confirm that the id exists for someone else.

## Why not a permission check?

A check such as “load the row, then compare `row.user_id`” works until a new
route forgets it. Putting `user_id` in the query makes the rule structural. The
database cannot return a row the query did not ask for.

## If something went wrong

**A task disappears after login**: it was created under a different account, or
the single-user database was reused. Use a fresh `todos-auth.db`.

**The foreign id returns `200`**: the query is missing the `user_id` condition.
Search every todo statement for it.

**`404` for your own task**: the session user id and the row's `user_id` differ.
Check the account you used to create the row.

## Save this step

```console
$ git add src/todo_web/sql/queries/todos.sql src/todo_web/web.py tests
$ git commit -m "Scope todos to their owner"
```

Next, a form needs proof that it came from this app and this session.

Next: [CSRF and form intent](/learn-py-web/part-7/csrf-and-form-intent/).
