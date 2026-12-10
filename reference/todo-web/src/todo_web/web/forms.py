"""Form parsing and friendly field errors."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr, ValidationError, field_validator

MIN_PASSWORD_LEN = 12


class SignupForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: SecretStr

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < MIN_PASSWORD_LEN:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LEN} characters.")
        return value


class LoginForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: SecretStr


class ForgotForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr


class ResetForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    password: SecretStr

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < MIN_PASSWORD_LEN:
            raise ValueError(f"Password must be at least {MIN_PASSWORD_LEN} characters.")
        return value


def form_errors(exc: ValidationError) -> dict[str, str]:
    errors: dict[str, str] = {}
    for error in exc.errors():
        field = str(error["loc"][0]) if error["loc"] else "form"
        message = str(error["msg"]).removeprefix("Value error, ")
        if field in errors:
            continue
        if field == "email":
            message = "Enter a valid email address."
        errors[field] = message
    return errors
