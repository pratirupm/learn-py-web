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
| `ParamSpec` | a type hint for the arguments a wrapper passes through |
| `TypeVar` | a type hint for a value whose type stays consistent |

## A timer decorator

```python title="src/first_python/decorators.py"
import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


def timed(function: Callable[P, R]) -> Callable[P, R]:
    @wraps(function)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        start = time.perf_counter()
        result = function(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{function.__name__}: {elapsed:.4f}s")
        return result

    return wrapper
```

`@wraps` copies the original name and docstring onto the wrapper. Without it,
every decorated function would be named `wrapper`, and debugging would be
harder.

Use it:

```python
@timed
def slow_add(a: int, b: int) -> int:
    return a + b
```

The decorator runs once, when the function is defined. The wrapper runs every
time the function is called.

## The behavior

Add a test that the decorator returns the original result and keeps the name:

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

Run the test. The printed line is captured; the return value is unchanged.

## A context manager

A context manager has `__enter__` and `__exit__`. The `with` statement calls
them around the block.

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

```python
with Connection() as connection:
    assert connection.open
assert not connection.open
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

FastAPI’s `@router.get("/")` is a decorator that registers a function. SQLAlchemy’s
`transaction()` is a context manager that commits on success and rolls back on
an exception. The book uses both without hiding the mechanics.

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
