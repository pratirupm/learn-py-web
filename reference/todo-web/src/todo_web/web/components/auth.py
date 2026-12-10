"""Signup, login, forgot, and reset pages."""

from __future__ import annotations

from htpy import (
    Element,
    a,
    button,
    div,
    form,
    h1,
    input,
    label,
    p,
    small,
)

from .icons import eye, eye_off
from .layout import csrf_input, page


def _error(errors: dict[str, str], field: str) -> Element | None:
    message = errors.get(field)
    return div(class_="invalid-feedback d-block")[message] if message else None


def _password_field(
    *,
    field_id: str = "password",
    label_text: str = "Password",
    autocomplete: str,
    hint: str | None = None,
    error: str | None = None,
    minlength: int | None = None,
) -> Element:
    described_by = f"{field_id}-hint" if hint else None
    return div(class_="mb-3")[
        label(class_="form-label", for_=field_id)[label_text],
        div(class_="password-field")[
            input(
                class_="form-control pe-5",
                type="password",
                id=field_id,
                name=field_id,
                autocomplete=autocomplete,
                required=True,
                minlength=str(minlength) if minlength is not None else None,
                aria_describedby=described_by,
            ),
            button(
                class_="btn btn-icon btn-ghost password-toggle",
                type="button",
                data_toggle_password=field_id,
                aria_controls=field_id,
                aria_label="Show password",
                aria_pressed="false",
                title="Show password",
            )[eye(), eye_off()],
        ],
        small(class_="form-text", id=described_by)[hint] if hint else None,
        _error({"password": error}, "password") if error else None,
    ]


def _auth_card(content: Element) -> Element:
    return div(class_="card border rounded-3")[div(class_="card-body p-4")[content]]


def signup_page(
    csrf_token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Sign up",
        div(class_="auth-panel")[
            h1(class_="h3 fw-semibold mb-1")["Sign up"],
            p(class_="text-body-secondary mb-3")["Create a private list and start adding tasks."],
            _auth_card(
                form(action="/signup", method="post")[
                    csrf_input(csrf_token),
                    p(class_="small text-body-secondary mb-3")["All fields are required."],
                    div(class_="mb-3")[
                        label(class_="form-label", for_="email")["Email"],
                        input(
                            class_="form-control",
                            type="email",
                            id="email",
                            name="email",
                            value=email,
                            autocomplete="email",
                            required=True,
                        ),
                        _error(current_errors, "email"),
                    ],
                    _password_field(
                        autocomplete="new-password",
                        hint="At least 12 characters. A passphrase is fine.",
                        error=current_errors.get("password"),
                        minlength=12,
                    ),
                    button(
                        class_="btn btn-primary w-100",
                        type="submit",
                    )["Create account"],
                    p(class_="small text-body-secondary mt-3 mb-0")[
                        "Already have an account? ",
                        a(class_="link-body-emphasis", href="/login")["Log in"],
                    ],
                ]
            ),
        ],
        token=csrf_token,
        shell="auth",
    )


def login_page(
    csrf_token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Log in",
        div(class_="auth-panel")[
            h1(class_="h3 fw-semibold mb-1")["Log in"],
            p(class_="text-body-secondary mb-3")["Sign in to see your private list."],
            _auth_card(
                form(action="/login", method="post")[
                    csrf_input(csrf_token),
                    div(class_="alert alert-danger", role="alert")[current_errors["form"]]
                    if current_errors.get("form")
                    else None,
                    div(class_="mb-3")[
                        label(class_="form-label", for_="email")["Email"],
                        input(
                            class_="form-control",
                            type="email",
                            id="email",
                            name="email",
                            value=email,
                            autocomplete="email",
                            required=True,
                        ),
                        _error(current_errors, "email"),
                    ],
                    _password_field(
                        autocomplete="current-password",
                        error=current_errors.get("password"),
                    ),
                    button(
                        class_="btn btn-primary w-100",
                        type="submit",
                    )["Log in"],
                    p(class_="small text-body-secondary mt-3 mb-0")[
                        a(class_="link-body-emphasis", href="/forgot-password")[
                            "Forgot your password?"
                        ],
                    ],
                ]
            ),
        ],
        token=csrf_token,
        shell="auth",
    )


def forgot_page(
    csrf_token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Forgot password",
        div(class_="auth-panel")[
            h1(class_="h3 fw-semibold mb-1")["Forgot password"],
            p(class_="text-body-secondary mb-3")[
                "Enter your email and we will send a reset link if it is registered."
            ],
            _auth_card(
                form(action="/forgot-password", method="post")[
                    csrf_input(csrf_token),
                    div(class_="mb-3")[
                        label(class_="form-label", for_="email")["Email"],
                        input(
                            class_="form-control",
                            type="email",
                            id="email",
                            name="email",
                            value=email,
                            autocomplete="email",
                            required=True,
                        ),
                        _error(current_errors, "email"),
                    ],
                    button(
                        class_="btn btn-primary w-100",
                        type="submit",
                    )["Send reset link"],
                    p(class_="small text-body-secondary mt-3 mb-0")[
                        a(class_="link-body-emphasis", href="/login")["Back to log in"],
                    ],
                ]
            ),
        ],
        token=csrf_token,
        shell="auth",
    )


def reset_page(
    token_in_url: str,
    csrf_token: str,
    errors: dict[str, str] | None = None,
) -> Element:
    current_errors = errors or {}
    return page(
        "Reset password",
        div(class_="auth-panel")[
            h1(class_="h3 fw-semibold mb-1")["Reset password"],
            p(class_="text-body-secondary mb-3")["Choose a new password for your account."],
            _auth_card(
                form(action=f"/reset-password/{token_in_url}", method="post")[
                    csrf_input(csrf_token),
                    _password_field(
                        label_text="New password",
                        autocomplete="new-password",
                        hint="At least 12 characters. A passphrase is fine.",
                        error=current_errors.get("password"),
                        minlength=12,
                    ),
                    button(
                        class_="btn btn-primary w-100",
                        type="submit",
                    )["Save new password"],
                    p(class_="small text-body-secondary mt-3 mb-0")[
                        a(class_="link-body-emphasis", href="/login")["Back to log in"],
                    ],
                ]
            ),
        ],
        token=csrf_token,
        shell="auth",
    )
