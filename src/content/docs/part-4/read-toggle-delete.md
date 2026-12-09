---
title: Read, toggle, delete
description: Add the three mutations that finish the todo loop.
---

A list that can only add tasks is not a todo list. This page adds the rest of the
loop: toggle a task done, delete it, and show the change after a redirect. Each
route uses one named SQL statement and the row id from the URL.

## New words

| Word | Meaning |
|---|---|
| route parameter | a named part of the path, such as `<int:todo_id>` |
| affected rows | the count of rows an `UPDATE` or `DELETE` changed |
| idempotent | repeating an action gives the same end state |
| POST-only | a route that refuses a `GET` |

## The queries

`src/todo_web/sql/queries/todos.sql` has one statement for each change:

<!-- verify: src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name toggle_todo :affected
UPDATE todos
SET done = 1 - done
WHERE id = :todo_id;
```

`1 - done` flips `0` to `1` and `1` to `0`. The `:affected` marker returns the
number of changed rows. A missing id changes zero rows, which becomes a `404`.

<!-- verify: src/todo_web/sql/queries/todos.sql -->
```sql title="src/todo_web/sql/queries/todos.sql"
-- :name delete_todo :affected
DELETE FROM todos
WHERE id = :todo_id;
```

## The routes

```python title="src/todo_web/web.py"
@bp.post("/todos/<int:todo_id>/toggle")
def toggle(todo_id: int) -> ResponseReturnValue:
    affected = get_db().queries.toggle_todo(todo_id=todo_id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)
```

Flask converts the path segment to an integer and passes it as `todo_id`. The
route is `POST` only; a `GET` gets `405` before the view runs.

```python title="src/todo_web/web.py"
@bp.get("/todos/<int:todo_id>/delete")
def confirm_delete(todo_id: int) -> str:
    row = get_db().queries.get_todo(todo_id=todo_id)
    if row is None:
        raise NotFound()
    return str(delete_page(Todo.model_validate(row)))


@bp.post("/todos/<int:todo_id>/delete")
def delete(todo_id: int) -> ResponseReturnValue:
    affected = get_db().queries.delete_todo(todo_id=todo_id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)
```

The list’s trash action is a link to the confirmation page. The `GET` only
renders the form; the `POST` is the only request that deletes. The `POST` ends
with a redirect, so a refresh does not repeat the change.

## The behavior

Create a task, toggle it, toggle it back, and delete it:

```python title="tests/test_router.py"
def test_toggle_flips_done_state(client) -> None:
    client.post("/todos", data={"title": "toggle me"})

    response = client.post("/todos/1/toggle")
    assert response.status_code == 303
    assert "<del>toggle me</del>" in client.get("/").text

    response = client.post("/todos/1/toggle")
    assert response.status_code == 303
    assert "<del>toggle me</del>" not in client.get("/").text
```

The component wraps a done title in `<del>`. The test checks the rendered text,
not the database directly, because the page is what a person sees.

```python title="tests/test_router.py"
def test_delete_confirmation_does_not_delete(client) -> None:
    client.post("/todos", data={"title": "delete me"})

    page = client.get("/todos/1/delete")
    assert page.status_code == 200
    assert "delete me" in page.text
    assert 'action="/todos/1/delete"' in page.text
    assert "delete me" in client.get("/").text

    assert client.post("/todos/1/delete").status_code == 303
    assert "delete me" not in client.get("/").text
    assert client.get("/todos/999/delete").status_code == 404
    assert client.post("/todos/999/delete").status_code == 404
```

## Why `POST` only?

A `GET` request can be made by a link, a page refresh, or a browser prefetch. A
change should require a form submission, which is a `POST`. The confirmation
page is safe to prefetch; the destructive action is not. That is the first step
toward CSRF protection in Part 7. The method is part of the contract, not a
detail.

## If something went wrong

**`404` for a task that exists**: the id in the URL is wrong, or the task was
deleted in another tab.

**`405` on the toggle link**: the link is a `GET`; use a form with
`method="post"`.

**The page does not change after the redirect**: the browser followed a cached
response. Send the `303` and let the next `GET` read fresh data.

## Save this step

```console
$ git add src/todo_web/sql/queries/todos.sql src/todo_web/web.py src/todo_web/components tests/test_router.py
$ git commit -m "Toggle and delete todos"
```

Next, filters and editing make the list useful for more than one task.

Next: [filters and editing](/learn-py-web/part-4/filters-and-editing/).
