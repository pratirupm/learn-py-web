"""Small inline SVGs used by the Bootstrap theme.

The paths live in one hidden sprite per page. Each task then carries only a
small ``<use>`` reference, which keeps a long list from repeating every path.
"""

from __future__ import annotations

from htpy import Element, path, svg, symbol, use

_PATHS: dict[str, tuple[str, ...]] = {
    "plus": ("M12 4.5v15m7.5-7.5h-15",),
    "check": ("m4.5 12.75 6 6 9-13.5",),
    "undo": ("M9 15 3 9m0 0 6-6M3 9h12a6 6 0 0 1 0 12h-3",),
    "pencil": (
        "m16.862 4.487 1.687-1.688a1.875 1.875 0 1 1 2.652 2.652"
        "L10.582 16.07a4.5 4.5 0 0 1-1.897 1.13L6 18l.8-2.685"
        "a4.5 4.5 0 0 1 1.13-1.897l8.932-8.931Z",
        "m19.5 7.125-2.625-2.625",
    ),
    "trash": ("M4 7h16M10 11v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3",),
    "back": ("M10.5 19.5 3 12m0 0 7.5-7.5M3 12h18",),
    "sun": (
        "M12 3v2.25m6.364.386-1.591 1.591M21 12h-2.25m-.386 6.364"
        "-1.591-1.591M12 18.75V21m-4.773-4.227-1.591 1.591M5.25 12H3"
        "m4.227-4.773L5.636 5.636M15.75 12a3.75 3.75 0 1 1-7.5 0 "
        "3.75 3.75 0 0 1 7.5 0Z",
    ),
    "moon": (
        "M21.752 15.002A9.72 9.72 0 0 1 18 15.75c-5.385 0-9.75-4.365"
        "-9.75-9.75 0-1.33.266-2.597.748-3.752A9.753 9.753 0 0 0 3 "
        "11.25C3 16.635 7.365 21 12.75 21a9.753 9.753 0 0 0 9.002-5.998Z",
    ),
    "logout": (
        "M15.75 9V5.25A2.25 2.25 0 0 0 13.5 3h-6a2.25 2.25 0 0 0-2.25 "
        "2.25v13.5A2.25 2.25 0 0 0 7.5 21h6a2.25 2.25 0 0 0 2.25-2.25"
        "V15m3 0-3-3m3 3-3 3m3-3H9",
    ),
    "envelope": (
        "M3 7.5 12 13l9-5.5M4.5 5.25h15A1.5 1.5 0 0 1 21 6.75v10.5"
        "a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 17.25V6.75"
        "a1.5 1.5 0 0 1 1.5-1.5Z",
    ),
    "eye": (
        "M2.036 12.322a1.012 1.012 0 0 1 0-.639C3.423 7.51 7.36 4.5 "
        "12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639"
        "C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007"
        "-9.963-7.178Z",
        "M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z",
    ),
    "eye_off": (
        "M3.98 8.223A10.477 10.477 0 0 0 1.934 12C3.226 16.338 7.244 "
        "19.5 12 19.5c.993 0 1.953-.138 2.863-.395M6.228 6.228"
        "A10.451 10.451 0 0 1 12 4.5c4.756 0 8.773 3.162 10.065 7.498"
        "a10.522 10.522 0 0 1-4.293 5.774M6.228 6.228 3 3m3.228 3.228"
        "3.65 3.65m7.894 7.894L21 21m-3.228-3.228-3.65-3.65m0 0"
        "a3 3 0 1 0-4.243-4.243m4.242 4.242L9.88 9.88",
    ),
}


def sprite() -> Element:
    """Render every icon once; pages reference it with ``<use>``."""

    return svg(class_="d-none", aria_hidden="true", focusable="false")[
        [
            symbol(id=f"icon-{name}", viewBox="0 0 24 24")[
                [path(d=value) for value in values]
            ]
            for name, values in _PATHS.items()
        ]
    ]


def _icon(name: str, *, size: int = 20, **attrs: str) -> Element:
    return svg(
        width=str(size),
        height=str(size),
        viewBox="0 0 24 24",
        fill="none",
        stroke="currentColor",
        stroke_width="1.8",
        stroke_linecap="round",
        stroke_linejoin="round",
        aria_hidden="true",
        focusable="false",
        **attrs,
    )[use(href=f"#icon-{name}")]


def plus() -> Element:
    return _icon("plus")


def check() -> Element:
    return _icon("check")


def undo() -> Element:
    return _icon("undo")


def pencil() -> Element:
    return _icon("pencil")


def trash() -> Element:
    return _icon("trash")


def back() -> Element:
    return _icon("back")


def sun() -> Element:
    return _icon("sun", data_theme_icon="sun")


def moon() -> Element:
    return _icon("moon", data_theme_icon="moon")


def logout() -> Element:
    return _icon("logout")


def envelope() -> Element:
    return _icon("envelope", size=28)


def eye() -> Element:
    return _icon("eye", data_password_icon="show")


def eye_off() -> Element:
    return _icon("eye_off", data_password_icon="hide")
