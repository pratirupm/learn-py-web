"""Page layout and shared error pages."""

from __future__ import annotations

from htpy import (
    Element,
    Node,
    a,
    body,
    footer,
    h1,
    head,
    header,
    html,
    link,
    main,
    meta,
    nav,
    p,
    small,
)
from htpy import title as title_tag

from ..domain import TodoFilter


def page(title: str, content: Node) -> Element:
    """Wrap page content in the shared document shell."""

    return html(lang="en")[
        head[
            meta(charset="utf-8"),
            meta(name="viewport", content="width=device-width, initial-scale=1"),
            title_tag[f"{title} · Todo"],
            link(rel="stylesheet", href="/static/pico.min.css"),
            link(rel="stylesheet", href="/static/a11y.css"),
        ],
        body[
            a(".skip-link", href="#main")["Skip to content"],
            header(".container")[nav(aria_label="Primary")[a(href="/")["Todo"]]],
            main("#main.container", tabindex="-1")[content],
            footer(".container")[
                p["A small todo app built with Flask, htpy, Pydantic, and SQLite."],
            ],
        ],
    ]


def error_page(status: int, message: str, request_id: str | None = None) -> Element:
    """A small, accessible error page."""

    content: list[Element] = [h1[f"Error {status}"], p(role="alert")[message]]
    if request_id:
        content.append(p[small[f"Request {request_id}"]])
    return page(f"Error {status}", content)


def filter_nav(current: TodoFilter) -> Element:
    """Render the all/active/done links."""

    def item(label: str, value: TodoFilter) -> Element:
        return a(
            href=f"/?filter={value.value}",
            aria_current="page" if current == value else None,
        )[label]

    return nav(aria_label="Filters")[
        item("All", TodoFilter.all),
        " · ",
        item("Active", TodoFilter.active),
        " · ",
        item("Done", TodoFilter.done),
    ]
