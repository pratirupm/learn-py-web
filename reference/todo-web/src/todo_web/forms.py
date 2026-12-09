"""Pydantic models for untrusted form and query data."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from .domain import TodoFilter, clean_title

Category = Literal["", "work", "personal", "errand", "learn"]


class TodoForm(BaseModel):
    """The create/update form."""

    model_config = ConfigDict(extra="ignore")

    title: str
    category: Category = ""

    @field_validator("title")
    @classmethod
    def title_must_be_clean(cls, value: str) -> str:
        return clean_title(value)


class TodoQuery(BaseModel):
    """The validated filter query string."""

    model_config = ConfigDict(extra="ignore")

    filter: TodoFilter = TodoFilter.all

    @property
    def done(self) -> int | None:
        match self.filter:
            case TodoFilter.active:
                return 0
            case TodoFilter.done:
                return 1
            case TodoFilter.all:
                return None


def form_errors(exc: ValidationError) -> dict[str, str]:
    """Turn Pydantic's structured errors into field -> friendly message."""

    errors: dict[str, str] = {}

    for error in exc.errors():
        location = error.get("loc") or ()
        if not location:
            continue
        field = str(location[0])
        message = str(error.get("msg", "Invalid value."))
        message = message.removeprefix("Value error, ")
        errors[field] = message

    return errors


def first_error(exc: ValidationError, field: str = "title") -> str:
    """Return one message for a compact form-level error."""

    messages = form_errors(exc)
    return messages.get(field) or next(iter(messages.values()), "Invalid value.")
