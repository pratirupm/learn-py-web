---
title: Classes, typing, and Pydantic
description: The model layer, from a plain class to a validated Pydantic model.
---

A class groups data and behavior. A dataclass writes the common methods. A
Pydantic model adds validation and coercion at a boundary. The app uses all
three ideas, for different jobs.

## A plain class

```python
class Todo:
    def __init__(self, title: str, done: bool = False) -> None:
        self.title = title
        self.done = done
```

`self` is the instance. `__init__` runs when the object is created.

## A dataclass

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Todo:
    title: str
    done: bool = False
```

`frozen=True` makes the value read-only. Two instances with equal fields compare
equal.

## A Pydantic model

```python
from pydantic import BaseModel, ConfigDict


class Todo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
```

`model_validate` builds a model from a dictionary:

```python
todo = Todo.model_validate({"id": 1, "title": "milk", "done": 0, "created_at": 1})
assert todo.done is False
```

Pydantic converts `0`/`1` to a boolean. `extra="ignore"` lets a row carry an
extra column without failing. `frozen=True` makes the result read-only.

## Forms

```python
from typing import Literal


class TodoForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    category: Literal["", "work", "personal", "errand", "learn"] = ""

    @field_validator("title")
    @classmethod
    def title_must_be_clean(cls, value: str) -> str:
        return clean_title(value)
```

The validator raises `ValueError` with a person-readable message. The route
catches `ValidationError` and turns it into a `422`.

## Secrets

```python
from pydantic import SecretStr

class SignupForm(BaseModel):
    email: EmailStr
    password: SecretStr
```

`SecretStr` masks the value in a `repr` and in a log. Call
`get_secret_value()` only where the value is hashed or checked.

## Settings

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_path: Path = Path("todos.db")
    port: int = 3000
```

Environment variables override the defaults. `Settings()` validates at startup,
so a bad port or a missing secret fails before the server listens.

## Protocols

PugSQL generates functions dynamically, so there is no static module type. The
app describes the functions it uses with a `Protocol`:

```python
class Queries(Protocol):
    def create_todo(self, title: str, category: str, created_at: int) -> int: ...
    def list_todos(self, done: int | None) -> Iterable[dict[str, Any]]: ...
```

The module is cast to the protocol once. The type checker can then check every
call.

## When to use which

| Need | Use |
|---|---|
| a small value with no validation | dataclass |
| untrusted form data | Pydantic model |
| a database row | Pydantic model |
| environment settings | Pydantic settings |
| a plain object with behavior | class |

Next: [htpy components](/learn-py-web/appendix/htpy-components/).
