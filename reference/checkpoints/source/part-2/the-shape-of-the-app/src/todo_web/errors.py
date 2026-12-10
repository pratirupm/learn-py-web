"""Errors raised by services, independent of HTTP."""

from __future__ import annotations


class DomainError(Exception):
    """Base class for expected application errors."""


class NotFound(DomainError):
    pass


class InvalidInput(DomainError):
    def __init__(self, errors: dict[str, str]) -> None:
        super().__init__(next(iter(errors.values()), "Invalid input"))
        self.errors = errors


class Conflict(DomainError):
    pass


class Unauthorized(DomainError):
    pass


class Forbidden(DomainError):
    pass
