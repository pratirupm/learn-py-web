"""A tiny mailer seam. Production swaps in a provider."""

from __future__ import annotations

import logging
from typing import Protocol

logger = logging.getLogger("todo_web.mail")


class Mailer(Protocol):
    def send_password_reset(self, to: str, link: str) -> None: ...


class ConsoleMailer:
    def send_password_reset(self, to: str, link: str) -> None:
        logger.info("password reset for %s: %s", to, link)


class FakeMailer:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def send_password_reset(self, to: str, link: str) -> None:
        self.messages.append((to, link))
