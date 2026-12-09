---
title: Classes and dataclasses
description: Group related values, write methods, and let dataclasses remove the boilerplate.
---

A class groups data and behavior under one name. A dataclass writes the common
methods for you. The app starts with a plain dataclass, then switches to
Pydantic when data crosses a boundary and needs validation.

## New words

| Word | Meaning |
|---|---|
| class | a blueprint for objects with data and methods |
| instance | one object made from a class |
| method | a function defined inside a class |
| dataclass | a class that generates `__init__`, `__repr__`, and equality |
| frozen | read-only after creation |

## A plain class

```python title="src/first_python/models.py"
class Todo:
    def __init__(self, title: str, done: bool = False) -> None:
        self.title = title
        self.done = done

    def label(self) -> str:
        return "Done" if self.done else "Active"
```

`__init__` runs when you create an instance. `self` is the instance being built.
`label` is a method; it reads the instance's fields.

```python
todo = Todo("buy milk")
assert todo.label() == "Active"
```

## A dataclass

The `__init__`, `__repr__`, and equality methods are predictable. A dataclass
generates them:

```python title="src/first_python/models.py"
from dataclasses import dataclass


@dataclass(frozen=True)
class Todo:
    title: str
    done: bool = False

    def label(self) -> str:
        return "Done" if self.done else "Active"
```

`frozen=True` makes the value read-only. Two todos with the same fields compare
equal, which makes tests read nicely:

```python title="tests/test_models.py"
from first_python.models import Todo


def test_todos_compare_by_value() -> None:
    assert Todo("buy milk") == Todo("buy milk")
```

## The behavior

A todo keeps a title and a done flag. The created timestamp arrives with the
Pydantic model in Part 2. Add a test for the shape and the label:

```python title="tests/test_models.py"
def test_label_reflects_done() -> None:
    assert Todo("buy milk").label() == "Active"
    assert Todo("buy milk", done=True).label() == "Done"
```

Run the test. It passes with the dataclass. No extra code is needed.

## Why Pydantic later?

A dataclass trusts its caller. `Todo(123)` creates a todo with an integer title
if the type checker is not watching. A Pydantic model validates the input and
converts it. The app uses Pydantic for forms and database rows because those are
boundaries where bad data can arrive.

We keep the dataclass lesson because it shows what a model is. In Part 2 the
same shape becomes a Pydantic model.

## Inheritance is not the goal

You can build a deep class hierarchy in Python. The app does not. It uses small
classes, composition, and functions. A todo is not a kind of database; it is a
value that a database returns.

## If something went wrong

**`TypeError: Todo.__init__() missing 1 required positional argument`**: the
title was omitted.

**`dataclasses.FrozenInstanceError`**: you tried to change a frozen field.
Create a new value instead.

**`AttributeError: 'Todo' object has no attribute ...`**: the field name is
spelled differently in the class and the caller.

## Save this step

```console
$ git add src/first_python/models.py tests/test_models.py
$ git commit -m "Model a todo"
```

Next, tests and exceptions make failure a normal part of the design.

Next: [tests and exceptions](/learn-py-web/part-1/tests-and-exceptions/).
