---
title: Filters and editing
description: Validate query strings, prefill an edit form, and update a title.
---

A long list needs a way to narrow itself. A wrong title needs a way to change.
Both features arrive here, and both reuse the validation and form patterns from
Part 3.

## New words

| Word | Meaning |
|---|---|
| query string | the `?filter=active` part of a URL |
| enum | a type with a fixed set of values |
| prefill | put an existing value into a form |
| draft | the value kept after a validation error |

## The filter model

```python title="src/todo_web/domain.py"
class TodoFilter(StrEnum):
    """The supported views of the todo list."""

    all = "all"
    active = "active"
    done = "done"
```

`StrEnum` means the values behave like strings. The query model uses it:

<!-- no-verify: docstring omitted -->
```python title="src/todo_web/forms.py"
class TodoQuery(BaseModel):
    model_config = ConfigDict(extra="ignore")

    filter: TodoFilter = TodoFilter.all

    @property
    def done(self) -> int | None:
        match self.filter:
            case TodoFilter.active:
                return 0
            case TodoFilter.done:
                return 1
            case TodoFilter.all:
                return None
```

An unknown filter raises `ValidationError`, and the route returns `400`. The
`done` property maps the name to the three values the SQL query understands.

## The list

The route passes the query to the database:

```python title="src/todo_web/web.py"
@bp.get("/")
def index() -> str:
    query, error = _filter()
    if query is None:
        raise AppError(400, error or "Bad request.")

    return str(index_page(_todos(query.done), query.filter, _counts()))
```

The component shows the three links and marks the current one with
`aria-current`:

```python title="src/todo_web/components/layout.py"
return nav(class_="nav nav-underline gap-3 mb-3", aria_label="Filter tasks")[
    item("All", TodoFilter.all, all_count),
    item("Active", TodoFilter.active, active_count),
    item("Done", TodoFilter.done, done_count),
]
```

`aria-current="page"` tells a screen reader which view is active. Bootstrap’s
`nav-underline` gives the current link a visual underline; the counts come from
the same aggregate row as the list.

## The edit form

The edit route reads the row first:

```python title="src/todo_web/web.py"
@bp.get("/todos/<int:todo_id>/edit")
def edit(todo_id: int) -> str:
    row = get_db().queries.get_todo(todo_id=todo_id)
    if row is None:
        raise NotFound()
    return str(edit_page(Todo.model_validate(row)))
```

The component puts the title into a textarea, so a long task wraps while it is
edited:

```python title="src/todo_web/components/todos.py"
textarea(
    class_="form-control",
    id="title",
    name="title",
    rows="4",
    maxlength="200",
    aria_required="true",
)[draft if draft is not None else todo.title]
```

The category select sits below it and is preserved the same way.

The update route validates the new title. A bad value re-renders the edit page
with `422` and the draft; a missing row is `404`.

## The behavior

```python title="tests/test_router.py"
def test_filters_return_matching_subsets(client) -> None:
    client.post("/todos", data={"title": "alpha-task"})
    client.post("/todos", data={"title": "beta-task"})
    client.post("/todos/1/toggle")

    active = client.get("/?filter=active").text
    assert "beta-task" in active
    assert "alpha-task" not in active

    done = client.get("/?filter=done").text
    assert "alpha-task" in done
    assert "beta-task" not in done

    assert client.get("/?filter=lol").status_code == 400
```

The test drives the browser's URL shape. It does not call the query model
directly. The URL is part of the app's public surface, so it deserves a test.

## If something went wrong

**`400` on a valid filter**: the query model and the component use different
spellings. Keep one enum.

**The edit form is empty**: the `value` attribute is missing or the draft is
`None` when it should be the stored title.

**A missing row is `200`**: the route did not check the `None` result before
rendering.

## Save this step

```console
$ git add src/todo_web/domain.py src/todo_web/forms.py src/todo_web/web.py src/todo_web/components tests/test_router.py
$ git commit -m "Filter and edit todos"
```

Next, we test the app from outside the process, with a real socket.

Next: [from the outside](/learn-py-web/part-4/from-the-outside/).
