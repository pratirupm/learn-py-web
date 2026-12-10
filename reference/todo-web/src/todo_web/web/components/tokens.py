"""API token management page."""

from __future__ import annotations

from htpy import Element, button, div, form, h1, h2, input, label, li, p, small, span, ul

from ...models import User
from .layout import csrf_input, page


def _code(value: str) -> Element:
    from htpy import code

    return code(
        class_="text-body bg-body-secondary border rounded px-1 user-select-all",
    )[value]


def tokens_page(
    tokens: list[dict[str, object]],
    user: User,
    token: str,
    *,
    new_token: str | None = None,
    error: str | None = None,
) -> Element:
    return page(
        "API tokens",
        [
            h1(class_="h3 fw-semibold mb-3")["API tokens"],
            p(class_="text-body-secondary")[
                "Tokens let scripts and other clients call the JSON API. "
                "The raw value is shown once."
            ],
            div(class_="alert alert-success", role="alert")[
                p(class_="fw-semibold mb-1")["Copy this token now."],
                div(class_="d-flex flex-wrap align-items-center gap-2")[
                    _code(new_token),
                    small(class_="text-body-secondary")["Treat it like a password."],
                ],
            ]
            if new_token
            else None,
            div(class_="alert alert-danger", role="alert")[error] if error else None,
            div(class_="card border rounded-3 mb-4")[
                div(class_="card-body p-4")[
                    h2(class_="h5 mb-3")["Create a token"],
                    form(action="/tokens", method="post")[
                        csrf_input(token),
                        div(class_="mb-3")[
                            label(class_="form-label", for_="name")["Name"],
                            input(
                                class_="form-control",
                                id="name",
                                name="name",
                                placeholder="deploy script",
                                required=True,
                            ),
                        ],
                        div(class_="form-check mb-2")[
                            input(
                                class_="form-check-input",
                                type="checkbox",
                                id="write",
                                name="write",
                                value="1",
                            ),
                            label(class_="form-check-label", for_="write")[
                                "Allow writes (todos:write)"
                            ],
                        ],
                        p(class_="form-text")["Read access (todos:read) is always included."],
                        button(class_="btn btn-primary", type="submit")["Create token"],
                    ],
                ]
            ],
            h2(class_="h5 mb-2")["Your tokens"],
            ul(class_="list-unstyled d-flex flex-column gap-2")[
                [_token_item(item, token) for item in tokens]
            ]
            if tokens
            else p(class_="text-body-secondary")["No tokens yet."],
        ],
        user=user,
        token=token,
        shell="narrow",
    )


def _token_item(item: dict[str, object], token: str) -> Element:
    return li[
        div(class_="card border rounded-3")[
            div(class_="card-body d-flex flex-wrap align-items-center gap-2")[
                div(class_="flex-grow-1")[
                    span(class_="fw-semibold")[str(item["name"])],
                    span(class_="small text-body-secondary ms-2")[str(item["scopes"])],
                ],
                form(action=f"/tokens/{item['id']}/revoke", method="post")[
                    csrf_input(token),
                    button(class_="btn btn-outline-danger btn-sm", type="submit")["Revoke"],
                ],
            ]
        ]
    ]
