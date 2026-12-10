"""A tiny mailer seam. Production swaps in a provider."""

from __future__ import annotations

import logging
from typing import Protocol

logger = logging.getLogger("todo_web.mail")


class Mailer(Protocol):
    def send_password_reset(self, to: str, link: str) -> None: ...


class ConsoleMailer:
    def __init__(self, *, show_link: bool = True) -> None:
        self.show_link = show_link

    def send_password_reset(self, to: str, link: str) -> None:
        if self.show_link:
            logger.info("password reset for %s: %s", to, link)
        else:
            logger.info("password reset requested")


class FakeMailer:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def send_password_reset(self, to: str, link: str) -> None:
        self.messages.append((to, link))
