---
title: Classes, typing, and Pydantic
description: The model layer, from a plain class to a validated Pydantic model.
---

A class groups data and behavior. A dataclass writes the common methods. A
Pydantic model adds validation and coercion at a boundary. The app uses all
three ideas, for different jobs.

## A plain class

```python
class Task:
    def __init__(self, title: str, done: bool = False) -> None:
        self.title = title
        self.done = done
```

`self` is the instance. `__init__` runs when the object is created.

## A dataclass

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    title: str
    done: bool = False
```

`frozen=True` makes the value read-only. Two instances with equal fields compare
equal.

## A Pydantic model

```python
from pydantic import BaseModel, ConfigDict


class Task(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    title: str
    category: str = ""
    done: bool
    created_at: int
```

`model_validate` builds a model from a dictionary:

```python
task = Task.model_validate(
    {"id": 1, "user_id": 1, "title": "milk", "done": 0, "created_at": 1}
)
assert task.done is False
```

Pydantic converts `0`/`1` to a boolean. `extra="ignore"` lets a row carry an
extra column without failing. `frozen=True` makes the result read-only.

## Forms

```python
from typing import Literal


class TaskForm(BaseModel):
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
    port: int = 8000
```

Environment variables override the defaults. `Settings()` validates at startup,
so a bad port or a missing secret fails before the server listens.

## TypedDict for raw rows

A database row is a mapping. A `TypedDict` names the columns without adding
runtime validation:

```python
from typing import TypedDict


class TaskRow(TypedDict):
    id: int
    user_id: int
    title: str
    category: str
    done: int
    created_at: int
```

The query loader returns mappings. The service turns a `TaskRow` into a `Task`
with `model_validate`.

## Type aliases

A `TypeAlias` gives a name to a type that is used in several places:

```python
from typing import TypeAlias

TaskId: TypeAlias = int
Scopes: TypeAlias = frozenset[str]
```

The alias is documentation and a checker aid. It does not create a new runtime
type.

## Generics

A generic function keeps the type of its input:

```python
def first[T](items: list[T]) -> T:
    return items[0]
```

`first([1, 2])` is an `int`; `first(["a"])` is a `str`. The square brackets after
the function name declare the type parameter.

## Callable types

A `Callable` describes a function's parameters and return value:

```python
from collections.abc import Awaitable, Callable

Handler = Callable[[str], Awaitable[str]]
```

The app uses `Callable` in the decorator chapter and in middleware signatures.

## Protocols

A `Protocol` describes the methods an object must provide. The mailer is the
smallest example:

```python
class Mailer(Protocol):
    def send_password_reset(self, to: str, link: str) -> None: ...
```

The console mailer and the fake mailer both satisfy it. The auth service depends
on the protocol, not on a concrete provider.

## When to use which

| Need | Use |
|---|---|
| a small value with no validation | dataclass |
| untrusted form data | Pydantic model |
| a database row | Pydantic model or `TypedDict` |
| a name for a repeated type | `TypeAlias` |
| a function signature | `Callable` |
| a pluggable collaborator | `Protocol` |
| environment settings | Pydantic settings |
| a plain object with behavior | class |

Next: [htpy components](/learn-py-web/appendix/htpy-components/).
