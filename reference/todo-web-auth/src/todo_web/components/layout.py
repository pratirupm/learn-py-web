"""Page layout, navigation, and shared pages."""

from __future__ import annotations

from htpy import (
    BaseElement,
    Element,
    Node,
    a,
    body,
    button,
    code,
    div,
    form,
    h1,
    h2,
    head,
    header,
    html,
    input,
    link,
    main,
    meta,
    nav,
    p,
    script,
    span,
)
from htpy import title as title_tag

from ..domain import TodoFilter
from ..models import User
from .icons import envelope, logout, moon, sprite, sun

SHELLS = {
    "wide": "app-shell app-shell-wide container py-4",
    "narrow": "app-shell app-shell-narrow container py-4",
    "auth": "app-shell app-shell-auth container py-4",
}


def csrf_input(token: str) -> BaseElement:
    return input(type="hidden", name="csrf_token", value=token)


def theme_toggle() -> Element:
    return button(
        class_="btn btn-icon btn-outline-secondary theme-toggle",
        type="button",
        data_theme_toggle=True,
        aria_pressed="false",
        aria_label="Dark theme",
        title="Toggle dark theme",
    )[moon(), sun()]


def _skip_link() -> Element:
    return a(
        class_="visually-hidden-focusable link-body-emphasis d-block text-center py-3",
        href="#main",
    )["Skip to content"]


def _account_nav(user: User | None, token: str) -> Element:
    if user is None:
        return nav(class_="d-flex align-items-center gap-2", aria_label="Account")[
            theme_toggle(),
            a(
                class_=(
                    "small text-decoration-none d-inline-flex align-items-center "
                    "text-body-secondary"
                ),
                href="/login",
            )["Log in"],
            a(
                class_=(
                    "small text-decoration-none d-inline-flex align-items-center "
                    "link-body-emphasis fw-semibold"
                ),
                href="/signup",
            )["Sign up"],
        ]

    initial = user.email[0].upper() if user.email else "?"
    return nav(class_="d-flex align-items-center gap-2", aria_label="Account")[
        span(
            class_="avatar d-md-none",
            role="img",
            aria_label=f"Signed in as {user.email}",
            title=user.email,
        )[initial],
        span(
            class_=(
                "header-email small text-body-secondary text-truncate "
                "d-none d-md-inline-block"
            ),
            title=user.email,
        )[user.email],
        theme_toggle(),
        form(class_="m-0", action="/logout", method="post")[
            csrf_input(token),
            button(
                class_="btn btn-icon btn-outline-secondary",
                type="submit",
                aria_label="Log out",
                title="Log out",
            )[logout()],
        ],
    ]


def page(
    title: str,
    content: Node,
    *,
    user: User | None = None,
    token: str = "",
    shell: str = "auth",
) -> Element:
    """Wrap page content in the shared document shell."""

    return html(lang="en", data_bs_theme="light")[
        head[
            meta(charset="utf-8"),
            meta(name="viewport", content="width=device-width, initial-scale=1"),
            meta(name="color-scheme", content="light dark"),
            meta(name="theme-color", content="#fafafa"),
            title_tag[f"{title} · Todo"],
            link(rel="icon", href="/static/favicon.svg", type="image/svg+xml"),
            link(
                rel="preload",
                href="/static/fonts/inter-latin-var.woff2",
                **{"as": "font"},
                type="font/woff2",
                crossorigin="",
            ),
            link(rel="stylesheet", href="/static/bootstrap.min.css"),
            link(rel="stylesheet", href="/static/app.css"),
            script(src="/static/theme-boot.js"),
        ],
        body[
            sprite(),
            div(class_=SHELLS[shell])[
                _skip_link(),
                header(
                    class_=(
                        "app-header d-flex align-items-center justify-content-between "
                        "gap-2 border-bottom pb-3 mb-4"
                    )
                )[
                    a(
                        class_="fs-5 fw-semibold text-body text-decoration-none",
                        href="/",
                    )["Todo"],
                    _account_nav(user, token),
                ],
                main("#main", tabindex="-1")[content],
            ],
            script(src="/static/app.js", defer=True),
        ],
    ]


def error_page(status: int, message: str, request_id: str | None = None) -> Element:
    content: list[Element] = [
        h1(class_="h3 fw-semibold mb-3")[f"Error {status}"],
        div(
            class_="alert alert-danger" if status >= 500 else "alert alert-secondary",
            role="alert",
        )[message],
    ]
    if request_id:
        content.append(
            div(class_="d-flex flex-wrap align-items-center gap-2 mt-3")[
                p(class_="small text-body-secondary mb-0")[
                    "Request ",
                    code(
                        id="request-id",
                        class_=(
                            "text-body bg-body-secondary border rounded px-1 "
                            "user-select-all"
                        ),
                    )[request_id],
                ],
                button(
                    class_="btn btn-outline-secondary",
                    type="button",
                    data_copy="request-id",
                    data_copy_status="copy-status",
                    aria_label="Copy request ID",
                    title="Copy request ID",
                    hidden=True,
                )["Copy"],
                span(
                    id="copy-status",
                    class_="small text-success-emphasis",
                    role="status",
                ),
            ]
        )
    content.append(
        div(class_="card border rounded-3 mt-3")[
            div(class_="card-body p-4")[
                h2(class_="h5 mb-2")["What you can do"],
                p["Go back to the list, or log in if you were signed out."],
                div(class_="d-flex flex-wrap gap-2")[
                    a(class_="btn btn-primary", href="/")["Back to tasks"],
                    a(class_="btn btn-link link-body-emphasis", href="/login")[
                        "Log in"
                    ],
                ],
            ]
        ]
    )
    return page(f"Error {status}", content, shell="narrow")


def message_page(title: str, message: str) -> Element:
    return page(
        title,
        div(class_="panel-narrow")[
            div(
                class_=(
                    "terminal-icon d-inline-flex align-items-center "
                    "justify-content-center bg-info-subtle text-info-emphasis "
                    "rounded-circle mb-3"
                )
            )[envelope()],
            h1(class_="h3 fw-semibold mb-1")[title],
            p(class_="text-body-secondary mb-3")[message],
            div(class_="card border rounded-3")[
                div(class_="card-body p-4")[
                    p(class_="mb-4")[
                        "Open the link in the email, choose a new password, and "
                        "sign in again."
                    ],
                    a(class_="btn btn-outline-secondary", href="/login")[
                        "Back to log in"
                    ],
                ]
            ],
        ],
        shell="narrow",
    )


def filter_nav(
    current: TodoFilter,
    counts: tuple[int, int, int],
) -> Element:
    def item(label: str, value: TodoFilter, count: int) -> Element:
        active = current == value
        return a(
            class_="nav-link active" if active else "nav-link",
            href=f"/?filter={value.value}",
            aria_current="page" if active else None,
        )[
            label,
            span(class_="small fw-normal text-body-secondary ms-1")[str(count)],
        ]

    all_count, active_count, done_count = counts
    return nav(
        class_="nav nav-underline gap-3 mb-3",
        aria_label="Filter tasks",
    )[
        item("All", TodoFilter.all, all_count),
        item("Active", TodoFilter.active, active_count),
        item("Done", TodoFilter.done, done_count),
    ]
