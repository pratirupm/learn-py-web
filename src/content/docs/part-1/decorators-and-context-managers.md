---
title: Decorators and context managers
description: Wrap functions with decorators and manage setup with with.
---

A decorator changes a function without editing its body. A context manager runs
setup and cleanup around a block. FastAPI routes are decorators; database
transactions are context managers. Both ideas are easier to read once you write
one by hand.

## New words

| Word | Meaning |
|---|---|
| decorator | a function that takes a function and returns a new one |
| wrapper | the function a decorator returns |
| closure | a function that remembers a value from its enclosing scope |
| context manager | an object with setup and cleanup around `with` |
| protocol | the methods an object must provide |
| type parameter | a name for a type inside a generic function or class |

## The behavior

The `timed` decorator prints how long a function took and returns the original
result. It also keeps the function's name.

Write the test in `tests/test_decorators.py`:

```python title="tests/test_decorators.py"
from first_python.decorators import timed


@timed
def add(a: int, b: int) -> int:
    return a + b


def test_timed_returns_the_result(capsys) -> None:
    assert add(2, 3) == 5
    assert add.__name__ == "add"
    assert "add:" in capsys.readouterr().out
```

Run it:

```console
$ uv run pytest tests/test_decorators.py
...
ModuleNotFoundError: No module named 'first_python.decorators'
```

The import fails because the module does not exist yet. That is the next small
step.

## Make it pass

```python title="src/first_python/decorators.py"
import time
from collections.abc import Callable
from functools import wraps


def timed[**P, R](function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = function(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{function.__name__}: {elapsed:.4f}s")
        return result

    return wrapper
```

`def timed[**P, R]` declares two type parameters. `P` stands for the wrapped
function's parameters and `R` for its return type. The decorator still works at
runtime; the type parameters help the type checker.

`@wraps` copies the original name and docstring onto the wrapper. Without it,
every decorated function would be named `wrapper`, and debugging would be
harder.

The decorator runs once, when the function is defined. The wrapper runs every
time the function is called. Run the test again; it passes.

## A context manager

A context manager has `__enter__` and `__exit__`. The `with` statement calls
them around the block. Write the test first:

```python title="tests/test_contexts.py"
import pytest

from first_python.contexts import Connection


def test_connection_closes_after_the_block() -> None:
    with Connection() as connection:
        assert connection.open
    assert not connection.open


def test_connection_closes_after_an_error() -> None:
    connection = Connection()
    with pytest.raises(RuntimeError):
        with connection:
            raise RuntimeError("boom")
    assert not connection.open
```

The import fails until `contexts.py` exists. Make it pass:

```python title="src/first_python/contexts.py"
class Connection:
    def __init__(self) -> None:
        self.open = False

    def __enter__(self) -> "Connection":
        self.open = True
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.open = False
```

The `__exit__` method runs even when the block raises. That is why files and
database sessions close reliably.

`contextlib.contextmanager` turns a generator into a context manager:

```python
from contextlib import contextmanager


@contextmanager
def opened(connection: Connection):
    connection.open = True
    try:
        yield connection
    finally:
        connection.open = False
```

The code before `yield` is setup; the code after is cleanup. The `finally` block
runs on success and on failure.

## Where the app uses this

FastAPI’s `@router.get("/")` is a decorator that registers a function.
SQLAlchemy’s `begin()` is a context manager that commits on success and rolls
back on an exception. The book uses both without hiding the mechanics.

## If something went wrong

**`TypeError: 'Connection' object does not support the context manager protocol`**:
the class is missing `__enter__` or `__exit__`.

**The decorator loses the function name**: add `@wraps(function)`.

**`RuntimeError: generator didn't yield`**: a `@contextmanager` function returned
before its `yield`.

## Save this step

```console
$ git add src/first_python/decorators.py src/first_python/contexts.py tests
$ git commit -m "Add a decorator and a context manager"
```

Next, the standard library gives us paths, JSON, time, and secure tokens.

Next: [the standard library toolkit](/learn-py-web/part-1/standard-library-toolkit/).
