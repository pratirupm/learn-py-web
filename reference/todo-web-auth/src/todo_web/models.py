"""Pydantic models for rows that cross the database boundary."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Todo(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    title: str
    category: str = ""
    done: bool
    created_at: int


class User(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    email: EmailStr
    password_hash: str = Field(repr=False)
    created_at: int


class Session(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    token_hash: str = Field(repr=False)
    created_at: int
    expires_at: int


class PasswordReset(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    user_id: int
    token_hash: str = Field(repr=False)
    created_at: int
    expires_at: int
    used_at: int | None
