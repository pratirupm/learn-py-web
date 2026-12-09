---
title: Tests and exceptions
description: Write tests that expect failure, read a traceback, and add a custom exception.
---

A test does not only check success. It also checks that bad input fails in the
way the app promises. Python uses exceptions for failure, and pytest gives us a
clear way to assert one.

## New words

| Word | Meaning |
|---|---|
| exception | an object that interrupts normal flow |
| raise | stop and signal an exception |
| `pytest.raises` | a block that expects an exception |
| traceback | the report of where an exception happened |
| fixture | setup code shared by tests |

## The behavior

`parse_id` takes text from a URL or a form and returns a positive integer. It
raises `InvalidId` for anything else.

Write the test first:

```python title="tests/test_errors.py"
import pytest

from first_python.errors import InvalidId, parse_id


def test_parse_id_accepts_a_number() -> None:
    assert parse_id("42") == 42


def test_parse_id_rejects_text() -> None:
    with pytest.raises(InvalidId, match="must be a number"):
        parse_id("abc")
```

`pytest.raises` fails if no exception is raised. The `match` argument checks the
message with a regular expression.

Run the tests; the import fails. Add the exception and the function:

```python title="src/first_python/errors.py"
class InvalidId(ValueError):
    """The text is not a positive integer."""


def parse_id(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as error:
        raise InvalidId("The id must be a number.") from error

    if value <= 0:
        raise InvalidId("The id must be positive.")

    return value
```

`InvalidId` inherits from `ValueError`, so callers that already catch
`ValueError` still work. `raise ... from error` keeps the original cause.

Run the tests:

```console
$ uv run pytest tests/test_errors.py
2 passed in 0.01s
```

## Reading a traceback

A traceback has three useful parts: the last line with the exception, the file
and line for each call, and the code line itself. Read the last line first.

```console
$ uv run pytest
...
E   first_python.errors.InvalidId: The id must be a number.
```

The `E` line is pytest's summary of the exception. The lines above it show where
the test called the function and where the exception was raised.

## A fixture

A fixture is setup that pytest runs for you. The app uses fixtures for a
temporary database, a test client, and a fake clock.

```python title="tests/test_errors.py"
import pytest

from first_python.errors import parse_id


@pytest.fixture
def valid_id() -> int:
    return parse_id("7")


def test_fixture_value(valid_id: int) -> None:
    assert valid_id == 7
```

Fixtures keep tests short without hiding the setup. The name is the argument
name; pytest finds it by name. Run the file again; three tests pass.

## If something went wrong

**`DID NOT RAISE`**: the code returned instead of raising. Check the condition
that should reject the input.

**`Failed: DID NOT MATCH`**: the exception was raised, but its message does not
match the pattern. Check the text and the `match` string.

**`TypeError: exceptions must derive from BaseException`**: a class raised with
`raise` does not inherit from `Exception` or `ValueError`.

## Save this step

```console
$ git add src/first_python/errors.py tests/test_errors.py
$ git commit -m "Reject invalid ids"
```

Next, comprehensions and generators turn loops into expressions and streams.

Next: [comprehensions, iterators, generators](/learn-py-web/part-1/comprehensions-iterators-generators/).
