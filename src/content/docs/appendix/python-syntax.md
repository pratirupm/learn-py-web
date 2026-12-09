---
title: Python syntax
description: A compact reference for the syntax used in the book.
---

This page is a lookup table. It is not a replacement for the First Python pages.

## Values

```python
name = "Ada"          # str
count = 3             # int
price = 12.5          # float
ready = True          # bool
nothing = None        # None
```

Strings can use single or double quotes. An f-string inserts values:

```python
message = f"Hello, {name}!"
```

## Collections

```python
items = [1, 2, 3]             # list
point = (3, 4)                # tuple
scores = {"ada": 10}          # dict
tags = {"home", "work"}       # set
```

## Conditions

```python
if count > 0:
    print("positive")
elif count == 0:
    print("zero")
else:
    print("negative")
```

Python uses indentation, not braces. A colon opens a block.

## Loops

```python
for item in items:
    print(item)

for index, item in enumerate(items):
    print(index, item)
```

`enumerate` gives the index and the value. `zip` walks two collections in
parallel.

## Functions

```python
def greet(name: str, punctuation: str = "!") -> str:
    return f"Hello, {name}{punctuation}"
```

The annotation after the colon is a type hint. The arrow is the return type.
Defaults come after required arguments.

## Comprehensions

```python
doubled = [n * 2 for n in items]
evens = [n for n in items if n % 2 == 0]
by_name = {item: len(item) for item in items}
```

## Exceptions

```python
try:
    value = int(raw)
except ValueError as error:
    raise ValueError("Not a number.") from error
finally:
    print("done")
```

`finally` runs on success and failure. `raise ... from` keeps the original
cause.

## Classes

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Point:
    x: int
    y: int
```

A dataclass generates `__init__`, `__repr__`, and equality.

## Context managers

```python
with open("file.txt", encoding="utf-8") as handle:
    text = handle.read()
```

The file closes even if the block raises.

## Type hints

```python
def find(names: dict[int, str], user_id: int) -> str | None:
    return names.get(user_id)
```

`list[str]`, `dict[str, int]`, `str | None`, and `tuple[int, int]` are common.
Hints are checked by `uv check`, not enforced at runtime.

## Modules

```python
from todo_web.domain import clean_title
```

Import the names you use. Run the package with `python -m todo_web`.

Next: [classes, typing, and Pydantic](/learn-py-web/appendix/classes-typing-pydantic/).
