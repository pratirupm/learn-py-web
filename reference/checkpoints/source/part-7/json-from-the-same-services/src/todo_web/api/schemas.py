"""JSON contracts for the API."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    done: bool
    created_at: int


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = ""


class TaskUpdateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = ""


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorOut(BaseModel):
    error: ErrorBody
