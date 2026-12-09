---
title: Python for programmers
description: The Python ideas you need before the app, translated from what you already know.
---

Python is small on the surface and deep underneath. This page is a map for
someone who already programs. It is not a complete language course; it points
at the ideas the book uses and names the differences that surprise people.

## Indentation is structure

Python uses indentation to group code. A colon opens a block, and the lines
under it are indented by four spaces. There are no braces.

```python
def greet(name: str) -> str:
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"


print(greet("Ada"))
```

Mixing tabs and spaces causes an error. Configure your editor to insert four
spaces for a tab and the problem disappears.

## Types are hints, not walls

Python is dynamically typed: a variable can hold any object. Type hints are
checked by tools such as `ty`, not enforced at runtime.

```python
def format_price(cents: int) -> str:
    dollars = cents / 100
    return f"${dollars:.2f}"
```

The hint helps a reader and a checker. It does not stop someone from passing a
string at runtime. Pydantic is the tool that does check values at a boundary.

## `None` is the empty value

`None` means “no value.” It is not zero, an empty string, or false. Use `is None`
when you mean identity.

```python
def find_name(names: dict[int, str], user_id: int) -> str | None:
    return names.get(user_id)
```

`str | None` means “a string or `None`.” The `|` syntax is Python 3.10 and
later; this book targets 3.14.

## Truthiness

Empty collections, `0`, `""`, and `None` are false in a condition. Everything
else is true. That makes `if items:` a common test for a non-empty list.

```python
items: list[str] = []
if not items:
    print("Nothing here yet.")
```

## Exceptions instead of error returns

Python uses exceptions for errors. A function either returns a value or raises.
`try` and `except` catch them.

```python
def parse_id(raw: str) -> int:
    try:
        return int(raw)
    except ValueError as error:
        raise ValueError("The id must be a number.") from error
```

The `from error` keeps the original cause in the traceback. That is useful when
the message a person sees is friendlier than the one the parser produced.

## Classes and dataclasses

A class groups data and behavior. A dataclass writes the boring parts for you.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: int
    y: int
```

`frozen=True` makes the value read-only. We use dataclasses in First Python, then
switch to Pydantic models when data crosses a boundary and needs validation.

## Comprehensions

A comprehension builds a collection from a loop in one expression.

```python
titles = [todo.title for todo in todos if not todo.done]
```

Read it as “the title of each todo, for each todo, when it is not done.” Keep
comprehensions short; a loop is clearer when the logic grows.

## Generators

A function with `yield` produces values one at a time. It does not build the
whole list in memory.

```python
def active_titles(todos):
    for todo in todos:
        if not todo.done:
            yield todo.title
```

Generators can be consumed once. Convert one to a `list` when you need to walk
it twice.

## Decorators and context managers

A decorator wraps a function. Flask uses them to connect a URL to a view.

```python
@bp.get("/health")
def health() -> str:
    return "ok"
```

A context manager runs setup and cleanup around a block. `with` is the syntax.

```python
with open("todos.txt", encoding="utf-8") as handle:
    text = handle.read()
```

PugSQL’s `transaction()` is a context manager too: it commits on success and
rolls back on an exception.

## Modules and packages

A module is a `.py` file. A package is a directory with an `__init__.py`. The
book uses a `src/` layout:

```text
src/todo_web/
    __init__.py
    domain.py
    web.py
```

Imports are absolute from the package name: `from todo_web.domain import
clean_title`. Avoid relative imports that climb more than one level.

## Threads

A thread is a path of execution inside one process. Python’s default build has
a global interpreter lock (GIL), so threads are best for waiting on I/O, not for
CPU-heavy work. The concurrency page builds a counter with a lock and a
producer/consumer with a queue.

Next: [HTTP, HTML, and SQL](/learn-py-web/start/web-primer/).
