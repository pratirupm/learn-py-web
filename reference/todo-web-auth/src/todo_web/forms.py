"""Pydantic models for untrusted form and query data."""

from __future__ import annotations

from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    SecretStr,
    ValidationError,
    field_validator,
)

from .domain import TodoFilter, check_password, clean_title

Category = Literal["", "work", "personal", "errand", "learn"]


def _normalize_email(value: str) -> str:
    return value.strip().lower()


class TodoForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    category: Category = ""

    @field_validator("title")
    @classmethod
    def title_must_be_clean(cls, value: str) -> str:
        return clean_title(value)


class TodoQuery(BaseModel):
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


class SignupForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def password_must_be_strong(cls, value: SecretStr) -> SecretStr:
        check_password(value.get_secret_value())
        return value


class LoginForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class ForgotForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)


class ResetForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    password: SecretStr

    @field_validator("password")
    @classmethod
    def password_must_be_strong(cls, value: SecretStr) -> SecretStr:
        check_password(value.get_secret_value())
        return value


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
    messages = form_errors(exc)
    return messages.get(field) or next(iter(messages.values()), "Invalid value.")
