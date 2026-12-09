---
title: The first app test
description: Create the real project and make the first title rule pass.
---

Now we build the real project. In First Python we used scratch programs to learn
the language. This time the code stays, grows into a web app, and gets tests that
run for the rest of the book.

The first behavior is small: a task title must not be empty. We write the test
before the function exists, watch the import fail, and add the smallest code
that makes it pass. That loop is the engine of every step that follows.

## New words

| Word | Meaning |
|---|---|
| package | a project with a `pyproject.toml` and a `src/` package |
| domain | the rules that do not depend on HTTP or the database |
| validation | refusing input that breaks a rule |
| `ValueError` | the exception Python uses for a bad value |

## Make a home for the app

Move to the folder you made in the setup page. Create a uv project named
`todo-web`:

```console
$ uv init --package --vcs none --python 3.14 todo-web
$ cd todo-web
$ mkdir -p tests
$ uv add --dev pytest
```

`uv init --package --vcs none` creates `src/todo_web/` and `pyproject.toml`.
`uv add` writes `uv.lock`. `mkdir -p tests` creates the test folder. The package name uses an
underscore; the project name uses a hyphen. That is the Python convention.

## The first behavior

The app must not accept an empty task. A title is valid when it has text after
trimming spaces from both ends.

Write the test in `tests/test_domain.py`:

<!-- no-verify: simplified import -->
```python title="tests/test_domain.py"
from todo_web.domain import clean_title


def test_title_is_trimmed() -> None:
    assert clean_title("  buy milk  ") == "buy milk"
```

Run it:

```console
$ uv run pytest
...
ModuleNotFoundError: No module named 'todo_web.domain'
```

The import fails because `domain.py` does not exist. Create it with the rule:

<!-- no-verify: docstring omitted -->
```python title="src/todo_web/domain.py"
def clean_title(raw: str) -> str:
    title = raw.strip()

    if not title:
        raise ValueError("Task cannot be empty.")

    return title
```

`strip()` removes whitespace from both ends. The empty check runs after the
trim, so a title of spaces becomes empty and is rejected. Run the test:

```console
$ uv run pytest
1 passed in 0.01s
```

## A second behavior

Trimming is not enough. A title of spaces trims to an empty string, and the app
should reject it. Add the test:

<!-- verify: tests/test_domain.py -->
```python title="tests/test_domain.py"
def test_empty_title_is_rejected() -> None:
    with pytest.raises(ValueError, match="Task cannot be empty."):
        clean_title("   ")
```

The test file needs `import pytest` at the top. Run the suite; the new test
passes because the code already has the empty check. That is allowed: the test
still protects the behavior from a future change.

## A limit

Titles can grow without bound. The app should stop at 200 characters. Add a
constant and a test:

<!-- verify: src/todo_web/domain.py -->
```python title="src/todo_web/domain.py"
MAX_TITLE_LEN = 200
```

<!-- verify: tests/test_domain.py -->
```python title="tests/test_domain.py"
def test_too_long_title_is_rejected() -> None:
    long_title = "x" * (MAX_TITLE_LEN + 1)
    with pytest.raises(ValueError, match="too long"):
        clean_title(long_title)
```

Update the import at the top of `tests/test_domain.py` to
`from todo_web.domain import MAX_TITLE_LEN, clean_title`. Run the test. It fails
because the function still returns the long string. Add
the length check:

<!-- verify: src/todo_web/domain.py -->
```python title="src/todo_web/domain.py"
    if len(title) > MAX_TITLE_LEN:
        raise ValueError(f"Task is too long (max {MAX_TITLE_LEN} characters).")
```

`len` counts characters, not bytes. A title with accented letters or emoji has
more bytes than characters, and the limit is about what a person sees. Run the
suite:

```console
$ uv run pytest
3 passed in 0.01s
```

## If something went wrong

**`ModuleNotFoundError: No module named 'todo_web.domain'`**: the file is
missing, or you are outside the project folder.

**`DID NOT RAISE`**: the function returned where the test expected an error.
Check the empty and length conditions.

**`NameError: name 'MAX_TITLE_LEN' is not defined`**: the constant is below the
function, or the import is missing in the test.

## Save this step

```console
$ git init
$ git add .python-version pyproject.toml uv.lock src tests
$ git commit -m "Validate todo titles"
```

Next, the title needs a value to live on.

Next: [a todo is data](/learn-py-web/part-2/a-todo-is-data/).
