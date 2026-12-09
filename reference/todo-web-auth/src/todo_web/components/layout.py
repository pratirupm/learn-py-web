"""Page layout, navigation, and shared pages."""

from __future__ import annotations

from htpy import (
    BaseElement,
    Element,
    Node,
    a,
    body,
    button,
    footer,
    form,
    h1,
    head,
    header,
    html,
    input,
    link,
    main,
    meta,
    nav,
    p,
    small,
    span,
)
from htpy import title as title_tag

from ..domain import TodoFilter
from ..models import User


def csrf_input(token: str) -> BaseElement:
    return input(type="hidden", name="csrf_token", value=token)


def page(
    title: str,
    content: Node,
    *,
    user: User | None = None,
    token: str = "",
) -> Element:
    if user is None:
        account_nav: Element = nav(aria_label="Account")[
            a(href="/login")["Log in"],
            " · ",
            a(href="/signup")["Sign up"],
        ]
    else:
        account_nav = nav(aria_label="Account")[
            span[user.email],
            " ",
            form(action="/logout", method="post")[
                csrf_input(token),
                button(type="submit")["Log out"],
            ],
        ]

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
            header(".container")[
                nav(aria_label="Primary")[a(href="/")["Todo"]],
                account_nav,
            ],
            main("#main.container", tabindex="-1")[content],
            footer(".container")[
                p["A small todo app built with Flask, htpy, Pydantic, and SQLite."],
            ],
        ],
    ]


def error_page(status: int, message: str, request_id: str | None = None) -> Element:
    content: list[Element] = [h1[f"Error {status}"], p(role="alert")[message]]
    if request_id:
        content.append(p[small[f"Request {request_id}"]])
    return page(f"Error {status}", content)


def message_page(title: str, message: str) -> Element:
    return page(title, [h1[title], p[message], p[a(href="/login")["Back to login"]]])


def filter_nav(current: TodoFilter) -> Element:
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
