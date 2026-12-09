"""A small mailer seam for development and tests."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from threading import Lock
from typing import Protocol


class Mailer(Protocol):
    def send(self, to: str, subject: str, body: str) -> None: ...


@dataclass(frozen=True)
class Message:
    to: str
    subject: str
    body: str


class ConsoleMailer:
    """Print reset links in development only."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def send(self, to: str, subject: str, body: str) -> None:
        if not self.enabled:
            logging.getLogger("todo_web").warning(
                "mailer disabled; reset email not sent"
            )
            return
        print(f"\n--- {subject} ---\nTo: {to}\n\n{body}\n", file=sys.stderr)


class RecordingMailer:
    """Keep messages so tests can inspect the reset link."""

    def __init__(self) -> None:
        self._messages: list[Message] = []
        self._lock = Lock()

    def send(self, to: str, subject: str, body: str) -> None:
        with self._lock:
            self._messages.append(Message(to=to, subject=subject, body=body))

    @property
    def messages(self) -> list[Message]:
        with self._lock:
            return list(self._messages)

    @property
    def last(self) -> Message | None:
        messages = self.messages
        return messages[-1] if messages else None
