"""The routes that make up the todo app."""

from __future__ import annotations

import time
from typing import cast

from flask import Blueprint, current_app, redirect, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError

from .components.todos import delete_page, edit_page, index_page
from .db import Database
from .domain import TodoFilter
from .errors import AppError, NotFound
from .forms import TodoForm, TodoQuery, first_error
from .models import Todo

bp = Blueprint("web", __name__)


def get_db() -> Database:
    """Return the database attached to the current app."""

    return cast(Database, current_app.extensions["db"])


def _todos(done: int | None) -> list[Todo]:
    return [Todo.model_validate(row) for row in get_db().queries.list_todos(done=done)]


def _counts() -> tuple[int, int, int]:
    row = get_db().queries.todo_counts()
    return int(row["total"]), int(row["active"]), int(row["done"])


def _filter() -> tuple[TodoQuery | None, str | None]:
    try:
        return TodoQuery.model_validate(request.args.to_dict()), None
    except ValidationError:
        return None, "Invalid filter."


@bp.get("/health")
def health() -> str:
    return "ok"


@bp.get("/")
def index() -> str:
    query, error = _filter()
    if query is None:
        raise AppError(400, error or "Bad request.")

    return str(index_page(_todos(query.done), query.filter, _counts()))


@bp.post("/todos")
def create() -> ResponseReturnValue:
    try:
        form = TodoForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        query, _ = _filter()
        current_filter = query.filter if query else TodoFilter.all
        current_done = query.done if query else None
        return (
            str(
                index_page(
                    _todos(current_done),
                    current_filter,
                    _counts(),
                    error=first_error(exc),
                    draft=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                )
            ),
            422,
        )

    get_db().queries.create_todo(
        title=form.title,
        category=form.category,
        created_at=int(time.time()),
    )
    return redirect(url_for("web.index"), code=303)


@bp.post("/todos/<int:todo_id>/toggle")
def toggle(todo_id: int) -> ResponseReturnValue:
    affected = get_db().queries.toggle_todo(todo_id=todo_id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)


@bp.get("/todos/<int:todo_id>/delete")
def confirm_delete(todo_id: int) -> str:
    row = get_db().queries.get_todo(todo_id=todo_id)
    if row is None:
        raise NotFound()
    return str(delete_page(Todo.model_validate(row)))


@bp.post("/todos/<int:todo_id>/delete")
def delete(todo_id: int) -> ResponseReturnValue:
    affected = get_db().queries.delete_todo(todo_id=todo_id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)


@bp.get("/todos/<int:todo_id>/edit")
def edit(todo_id: int) -> str:
    row = get_db().queries.get_todo(todo_id=todo_id)
    if row is None:
        raise NotFound()
    return str(edit_page(Todo.model_validate(row)))


@bp.post("/todos/<int:todo_id>")
def update(todo_id: int) -> ResponseReturnValue:
    row = get_db().queries.get_todo(todo_id=todo_id)
    if row is None:
        raise NotFound()

    try:
        form = TodoForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                edit_page(
                    Todo.model_validate(row),
                    error=first_error(exc),
                    draft=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                )
            ),
            422,
        )

    affected = get_db().queries.update_todo(
        todo_id=todo_id,
        title=form.title,
        category=form.category,
    )
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)
