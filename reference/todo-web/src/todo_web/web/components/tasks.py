"""Task pages for the server-rendered MPA."""

from __future__ import annotations

from htpy import (
    Element,
    a,
    button,
    del_,
    div,
    form,
    h1,
    h2,
    input,
    label,
    li,
    option,
    p,
    select,
    span,
    textarea,
    ul,
)

from ...models import Task, TaskFilter, User
from .icons import back, check, pencil, plus, trash, undo
from .layout import csrf_input, filter_nav, page

CATEGORY_LABELS = {
    "work": "Work",
    "personal": "Personal",
    "errand": "Errand",
    "learn": "Learn",
}


def category_select(selected: str = "", field_id: str = "category") -> Element:
    return select(class_="form-select", id=field_id, name="category")[
        option(value="", selected=not selected)["No category"],
        [
            option(value=value, selected=value == selected)[label]
            for value, label in CATEGORY_LABELS.items()
        ],
    ]


def _category_badge(category: str) -> Element | None:
    label = CATEGORY_LABELS.get(category)
    if not label:
        return None
    return span(class_="badge bg-body-secondary text-body")[label]


def _task_item(task: Task, token: str) -> Element:
    done = task.done
    title: Element = (
        h2(class_="h6 mb-1 text-decoration-line-through text-body-secondary")[del_[task.title]]
        if done
        else h2(class_="h6 mb-1")[task.title]
    )
    toggle_label = "Mark as not done" if done else "Mark as done"

    return li(data_done="true" if done else "false")[
        div(class_="card border rounded-3 task-card")[
            div(class_="card-body d-flex flex-wrap align-items-start gap-2")[
                form(
                    class_="m-0 flex-shrink-0",
                    action=f"/tasks/{task.id}/toggle",
                    method="post",
                )[
                    csrf_input(token),
                    button(
                        class_=(
                            "btn btn-icon btn-outline-secondary" + (" text-success" if done else "")
                        ),
                        type="submit",
                        aria_label=f"{toggle_label}: {task.title}",
                        title=toggle_label,
                    )[undo() if done else check()],
                ],
                div(class_="task-copy")[
                    title,
                    _category_badge(task.category),
                    span(class_="small text-success-emphasis ms-1")["Done"] if done else None,
                ],
                div(
                    class_="d-flex flex-shrink-0 align-items-center gap-1 task-actions",
                    role="group",
                    aria_label="Task actions",
                )[
                    a(
                        class_="btn btn-icon btn-ghost",
                        href=f"/tasks/{task.id}/edit",
                        aria_label=f"Edit: {task.title}",
                        title="Edit",
                    )[pencil()],
                    a(
                        class_="btn btn-icon btn-ghost-danger",
                        href=f"/tasks/{task.id}/delete",
                        aria_label=f"Delete: {task.title}",
                        title="Delete",
                    )[trash()],
                ],
            ]
        ]
    ]


def _empty_state() -> Element:
    return div(class_="card border rounded-3")[
        div(class_="card-body py-5 text-center")[
            p(class_="fw-semibold mb-1")["Nothing here yet."],
            p(class_="small text-body-secondary mb-3")[
                "Add your first task to get started. A short list is a good list."
            ],
            a(
                class_="btn btn-outline-secondary",
                href="#title",
                data_focus_composer=True,
            )["Add a task"],
        ]
    ]


def tasks_page(
    tasks: list[Task],
    current_filter: TaskFilter,
    counts: tuple[int, int, int],
    user: User,
    token: str,
    error: str | None = None,
    draft: str = "",
    category: str = "",
) -> Element:
    total, active_count, _done_count = counts

    return page(
        "Tasks",
        [
            h1(class_="h3 fw-semibold mb-3")["Tasks"],
            p(class_="small text-body-secondary mb-3")[f"{active_count} active"],
            filter_nav(current_filter, counts),
            div(class_="alert alert-danger", role="alert")[error] if error else None,
            form(class_="mb-3", action="/tasks", method="post")[
                csrf_input(token),
                label(class_="visually-hidden", for_="title")["New task"],
                label(class_="visually-hidden", for_="new-category")["Category"],
                p(class_="small text-body-secondary mb-2", id="add-hint")[
                    "New task is required. Category is optional."
                ],
                div(class_="d-flex flex-column flex-sm-row gap-2")[
                    input(
                        class_="form-control flex-grow-1",
                        type="text",
                        id="title",
                        name="title",
                        value=draft,
                        placeholder="New task",
                        required=True,
                        maxlength="200",
                        aria_describedby="add-hint",
                    ),
                    div(class_="d-flex flex-wrap flex-shrink-0 gap-2")[
                        select(
                            class_="form-select add-category",
                            id="new-category",
                            name="category",
                            aria_describedby="add-hint",
                        )[
                            option(value="", selected=not category)["No category"],
                            [
                                option(value=value, selected=value == category)[label]
                                for value, label in CATEGORY_LABELS.items()
                            ],
                        ],
                        button(
                            class_="btn btn-icon btn-primary flex-shrink-0 ms-auto",
                            type="submit",
                            aria_label="Add task",
                            title="Add task",
                        )[plus()],
                    ],
                ],
            ],
            ul(
                class_="list-unstyled d-flex flex-column gap-2 mb-0",
                role="list",
                aria_label="Tasks",
            )[[_task_item(task, token) for task in tasks]]
            if tasks
            else _empty_state(),
            p(class_="visually-hidden", role="status")[f"Showing {total} tasks."],
        ],
        user=user,
        token=token,
        shell="wide",
    )


def edit_page(
    task: Task,
    user: User,
    token: str,
    error: str | None = None,
    draft: str | None = None,
    category: str | None = None,
) -> Element:
    current_category = task.category if category is None else category
    return page(
        f"Edit {task.title}",
        div(class_="panel-narrow")[
            div(class_="d-flex align-items-center gap-2 mb-3")[
                a(
                    class_="btn btn-icon btn-outline-secondary",
                    href="/tasks",
                    aria_label="Back to list",
                    title="Back to list",
                )[back()],
                h1(class_="h3 fw-semibold mb-0")["Edit task"],
            ],
            p["Change the title. Keep it specific enough to act on."],
            div(class_="card border rounded-3")[
                div(class_="card-body p-4")[
                    form(action=f"/tasks/{task.id}", method="post")[
                        csrf_input(token),
                        div(class_="mb-3")[
                            label(class_="form-label", for_="title")[
                                "Task ",
                                span(class_="text-body-secondary fw-normal")["(required)"],
                            ],
                            textarea(
                                class_="form-control",
                                id="title",
                                name="title",
                                rows="4",
                                maxlength="200",
                                aria_required="true",
                                aria_describedby="title-hint",
                            )[draft if draft is not None else task.title],
                            div(class_="form-text", id="title-hint")["Up to 200 characters."],
                            div(class_="invalid-feedback d-block")[error] if error else None,
                        ],
                        div(class_="mb-3")[
                            label(class_="form-label", for_="category")[
                                "Category ",
                                span(class_="text-body-secondary fw-normal")["(optional)"],
                            ],
                            category_select(current_category),
                        ],
                        button(class_="btn btn-primary w-100", type="submit")["Save changes"],
                    ]
                ]
            ],
        ],
        user=user,
        token=token,
        shell="narrow",
    )


def delete_page(task: Task, user: User, token: str) -> Element:
    return page(
        f"Delete {task.title}",
        div(class_="panel-narrow")[
            h1(class_="h3 fw-semibold mb-1")["Delete task"],
            div(class_="card border rounded-3")[
                div(class_="card-body p-4")[
                    p(class_="fw-semibold mb-3")[task.title],
                    div(class_="alert alert-danger")[
                        "Deleting this task removes it from your list permanently."
                    ],
                    form(action=f"/tasks/{task.id}/delete", method="post")[
                        csrf_input(token),
                        div(class_="d-flex flex-wrap gap-2")[
                            button(class_="btn btn-danger", type="submit")["Delete task"],
                            a(class_="btn btn-outline-secondary", href="/tasks")["Cancel"],
                        ],
                    ],
                ]
            ],
        ],
        user=user,
        token=token,
        shell="narrow",
    )
