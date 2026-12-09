"""The todo pages, written as Python components with htpy."""

from __future__ import annotations

from htpy import (
    Element,
    a,
    article,
    button,
    del_,
    form,
    h1,
    input,
    label,
    li,
    p,
    ul,
)

from ..domain import TodoFilter
from ..models import Todo
from .layout import filter_nav, page


def _task_item(todo: Todo) -> Element:
    title: Element = del_[todo.title] if todo.done else p[todo.title]
    toggle_label = "Mark active" if todo.done else "Mark done"

    return li[
        form(action=f"/todos/{todo.id}/toggle", method="post")[
            button(type="submit", aria_label=f"{toggle_label}: {todo.title}")[
                toggle_label
            ],
        ],
        title,
        a(href=f"/todos/{todo.id}/edit", aria_label=f"Edit: {todo.title}")["Edit"],
        form(action=f"/todos/{todo.id}/delete", method="post")[
            button(type="submit", aria_label=f"Delete: {todo.title}")["Delete"],
        ],
    ]


def index_page(
    todos: list[Todo],
    current_filter: TodoFilter,
    active_count: int,
    error: str | None = None,
    draft: str = "",
) -> Element:
    """The list page and its create form."""

    return page(
        "Todos",
        [
            h1["Todos"],
            p[f"{active_count} active"],
            filter_nav(current_filter),
            error and p(role="alert")[error] or None,
            form(action="/todos", method="post")[
                label(for_="title")["New task"],
                input(
                    type="text",
                    id="title",
                    name="title",
                    value=draft,
                    placeholder="What needs doing?",
                    required=True,
                    autofocus=True,
                ),
                button(type="submit")["Add"],
            ],
            ul(aria_label="Tasks")[
                [_task_item(todo) for todo in todos] or li["Nothing here yet."],
            ],
        ],
    )


def edit_page(
    todo: Todo, error: str | None = None, draft: str | None = None
) -> Element:
    """The edit form for one task."""

    return page(
        f"Edit {todo.title}",
        article[
            h1["Edit task"],
            error and p(role="alert")[error] or None,
            form(action=f"/todos/{todo.id}", method="post")[
                label(for_="title")["Task"],
                input(
                    type="text",
                    id="title",
                    name="title",
                    value=draft if draft is not None else todo.title,
                    required=True,
                    autofocus=True,
                ),
                button(type="submit")["Save"],
            ],
            p[a(href="/")["Back to the list"]],
        ],
    )
