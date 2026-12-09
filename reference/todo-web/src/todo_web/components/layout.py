"""Page layout and shared error pages."""

from __future__ import annotations

from htpy import (
    Element,
    Node,
    a,
    body,
    button,
    code,
    div,
    h1,
    h2,
    head,
    header,
    html,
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
from .icons import moon, sprite, sun

SHELLS = {
    "wide": "app-shell app-shell-wide container py-4",
    "narrow": "app-shell app-shell-narrow container py-4",
    "auth": "app-shell app-shell-auth container py-4",
}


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


def page(title: str, content: Node, *, shell: str = "wide") -> Element:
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
                    nav(class_="d-flex align-items-center gap-2", aria_label="Account")[
                        theme_toggle(),
                    ],
                ],
                main("#main", tabindex="-1")[content],
            ],
            script(src="/static/app.js", defer=True),
        ],
    ]


def error_page(status: int, message: str, request_id: str | None = None) -> Element:
    """A small, accessible error page."""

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
                p["Go back to the list and try again."],
                a(class_="btn btn-primary", href="/")["Back to tasks"],
            ]
        ]
    )
    return page(f"Error {status}", content, shell="narrow")


def filter_nav(
    current: TodoFilter,
    counts: tuple[int, int, int] | None = None,
) -> Element:
    """Render the all/active/done links."""

    def item(
        label: str,
        value: TodoFilter,
        count: int | None = None,
    ) -> Element:
        active = current == value
        children: list[Node] = [label]
        if count is not None:
            children.append(
                span(class_="small fw-normal text-body-secondary ms-1")[str(count)]
            )
        return a(
            class_="nav-link active" if active else "nav-link",
            href=f"/?filter={value.value}",
            aria_current="page" if active else None,
        )[children]

    all_count: int | None = counts[0] if counts else None
    active_count: int | None = counts[1] if counts else None
    done_count: int | None = counts[2] if counts else None
    return nav(
        class_="nav nav-underline gap-3 mb-3",
        aria_label="Filter tasks",
    )[
        item("All", TodoFilter.all, all_count),
        item("Active", TodoFilter.active, active_count),
        item("Done", TodoFilter.done, done_count),
    ]
