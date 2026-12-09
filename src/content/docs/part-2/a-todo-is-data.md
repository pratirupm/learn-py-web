---
title: A todo is data
description: Model a todo with Pydantic and convert a database row into a value.
---

A todo is not a web page, a form, or a database connection. It is a small value:
an id, a title, a done flag, and a creation time. Pydantic gives that value a
name, validates its shape, and makes it immutable.

## New words

| Word | Meaning |
|---|---|
| model | a class that describes data and its rules |
| `BaseModel` | the Pydantic base class |
| `model_validate` | build a model from a dictionary or object |
| frozen | the value cannot change after creation |
| coercion | turning `0` into `False` when the type asks for a boolean |

## Why not a dictionary?

A dictionary works until it does not. A key is spelled differently, a value is a
string instead of a number, or a row from the database has an extra column. A
model catches those problems at the boundary and gives every caller the same
shape.

## The behavior

A row from SQLite has `id`, `title`, `done`, and `created_at`. `done` is stored as
`0` or `1`. The model turns it into a boolean and refuses to change afterwards.

Add the dependency:

```console
$ uv add pydantic
```

Write the model:

<!-- verify: src/todo_web/models.py -->
```python title="src/todo_web/models.py"
from pydantic import BaseModel, ConfigDict


class Todo(BaseModel):
    ...
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
```

`category` defaults to an empty string, so a row without a category still
validates. `extra="ignore"` lets a row carry columns the model does not use.
`frozen=True`
makes an instance read-only. Pydantic validates `done` as a boolean and accepts
`0`/`1` from SQLite.

Write the test:

<!-- verify: tests/test_models.py -->
```python title="tests/test_models.py"
from todo_web.models import Todo


def test_row_is_coerced_into_a_todo() -> None:
    todo = Todo.model_validate(
        {"id": 1, "title": "buy milk", "done": 0, "created_at": 1}
    )

    assert todo.done is False
    assert todo.title == "buy milk"
```

Run the tests. The model accepts the row and converts `0` to `False`.

## The boundary

The app uses the model in two places: a database row becomes a `Todo`, and a
component receives a `Todo`. The model never touches SQL and never renders
itself. That separation keeps the data layer testable without a browser.

## A frozen value

```python
todo.title = "changed"
```

That line raises a validation error because the model is frozen. If a title
changes, the app updates the database and reads the row again. A new value is
clearer than a value that changes underneath a page render.

## Forms are models too

Later, `TodoForm` will validate the title from a form. It calls the same
`clean_title` function. The read model and the write form are separate because
they have different jobs: one describes stored data, the other describes
untrusted input.

## If something went wrong

**`ValidationError`**: a field is missing or has the wrong type. Read the first
error; it names the field.

**`TypeError: 'Todo' object does not support item assignment`**: you used a
dictionary operation on a model. Use attribute access.

**`pydantic_core.ValidationError: Extra inputs are not permitted`**: the model
uses `extra="forbid"`. Change it to `"ignore"` when rows may carry extra columns.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/models.py tests/test_models.py
$ git commit -m "Model a todo with Pydantic"
```

Next, the todo needs a place to live between requests.

Next: [a store you can test](/learn-py-web/part-2/a-store-you-can-test/).
