"""Signup, login, forgot, and reset pages."""

from __future__ import annotations

from htpy import Element, a, article, button, form, h1, input, label, p, small

from .layout import csrf_input, page


def _error(errors: dict[str, str], field: str) -> Element | None:
    message = errors.get(field)
    return p(role="alert")[message] if message else None


def signup_page(
    token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Sign up",
        article[
            h1["Sign up"],
            form(action="/signup", method="post")[
                csrf_input(token),
                label(for_="email")["Email"],
                input(
                    type="email",
                    id="email",
                    name="email",
                    value=email,
                    autocomplete="email",
                    required=True,
                ),
                _error(current_errors, "email"),
                label(for_="password")["Password"],
                input(
                    type="password",
                    id="password",
                    name="password",
                    autocomplete="new-password",
                    required=True,
                    aria_describedby="password-hint",
                ),
                small(id="password-hint")["At least 12 characters."],
                _error(current_errors, "password"),
                button(type="submit")["Create account"],
            ],
            p[a(href="/login")["Already have an account?"]],
        ],
        token=token,
    )


def login_page(
    token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Log in",
        article[
            h1["Log in"],
            form(action="/login", method="post")[
                csrf_input(token),
                label(for_="email")["Email"],
                input(
                    type="email",
                    id="email",
                    name="email",
                    value=email,
                    autocomplete="email",
                    required=True,
                ),
                _error(current_errors, "email"),
                label(for_="password")["Password"],
                input(
                    type="password",
                    id="password",
                    name="password",
                    autocomplete="current-password",
                    required=True,
                ),
                _error(current_errors, "password"),
                button(type="submit")["Log in"],
            ],
            p[a(href="/forgot-password")["Forgot your password?"]],
        ],
        token=token,
    )


def forgot_page(
    token: str,
    errors: dict[str, str] | None = None,
    email: str = "",
) -> Element:
    current_errors = errors or {}
    return page(
        "Forgot password",
        article[
            h1["Forgot password"],
            p["Enter your email and we will send a reset link if it is registered."],
            form(action="/forgot-password", method="post")[
                csrf_input(token),
                label(for_="email")["Email"],
                input(
                    type="email",
                    id="email",
                    name="email",
                    value=email,
                    autocomplete="email",
                    required=True,
                ),
                _error(current_errors, "email"),
                button(type="submit")["Send reset link"],
            ],
        ],
        token=token,
    )


def reset_page(
    token_in_url: str, csrf: str, errors: dict[str, str] | None = None
) -> Element:
    current_errors = errors or {}
    return page(
        "Reset password",
        article[
            h1["Reset password"],
            form(action=f"/reset-password/{token_in_url}", method="post")[
                csrf_input(csrf),
                label(for_="password")["New password"],
                input(
                    type="password",
                    id="password",
                    name="password",
                    autocomplete="new-password",
                    required=True,
                    aria_describedby="password-hint",
                ),
                small(id="password-hint")["At least 12 characters."],
                _error(current_errors, "password"),
                button(type="submit")["Save new password"],
            ],
            p[a(href="/login")["Back to login"]],
        ],
        token=csrf,
    )
