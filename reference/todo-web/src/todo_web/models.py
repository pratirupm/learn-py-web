"""Domain models shared by the web and API adapters."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, EmailStr


class TaskFilter(StrEnum):
    all = "all"
    active = "active"
    done = "done"


class Task(BaseModel):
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
    password_hash: str
    created_at: int
