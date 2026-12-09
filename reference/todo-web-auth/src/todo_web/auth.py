"""Passwords, sessions, and password-reset tokens."""

from __future__ import annotations

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from sqlalchemy.exc import IntegrityError

from .clock import Clock
from .config import Settings
from .db import Database
from .models import PasswordReset, Session, User

DUMMY_PASSWORD = "dummy-password-for-timing"


class AuthService:
    """The authentication rules that sit between routes and SQL."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        hasher: PasswordHasher,
        clock: Clock,
    ) -> None:
        self.db = database
        self.settings = settings
        self.hasher = hasher
        self.clock = clock
        self.dummy_hash = hasher.hash(DUMMY_PASSWORD)

    @staticmethod
    def token_hash(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    @staticmethod
    def new_token() -> str:
        return secrets.token_urlsafe(32)

    def hash_password(self, password: str) -> str:
        return self.hasher.hash(password)

    def verify_password(self, password_hash: str, password: str) -> bool:
        try:
            return self.hasher.verify(password_hash, password)
        except VerifyMismatchError, VerificationError, InvalidHashError:
            return False

    def create_user(self, email: str, password: str) -> User:
        now = self.clock.now()
        password_hash = self.hash_password(password)
        user_id = self.db.queries.create_user(
            email=email,
            password_hash=password_hash,
            created_at=now,
        )
        row = self.db.queries.user_by_id(user_id=user_id)
        assert row is not None
        return User.model_validate(row)

    def user_by_email(self, email: str) -> User | None:
        row = self.db.queries.user_by_email(email=email)
        return User.model_validate(row) if row else None

    def authenticate(self, email: str, password: str) -> User | None:
        user = self.user_by_email(email)

        if user is None:
            self.verify_password(self.dummy_hash, password)
            return None

        if not self.verify_password(user.password_hash, password):
            return None

        return user

    def create_session(self, user_id: int) -> str:
        now = self.clock.now()
        token = self.new_token()
        self.db.queries.create_session(
            user_id=user_id,
            token_hash=self.token_hash(token),
            created_at=now,
            expires_at=now + self.settings.session_ttl,
        )
        self.db.queries.delete_expired_sessions(now=now)
        return token

    def session_user(self, token: str | None) -> User | None:
        if not token:
            return None

        token_hash = self.token_hash(token)
        row = self.db.queries.session_by_hash(token_hash=token_hash)
        if row is None:
            return None

        session = Session.model_validate(row)
        if session.expires_at <= self.clock.now():
            self.db.queries.delete_session(token_hash=token_hash)
            return None

        user_row = self.db.queries.user_by_id(user_id=session.user_id)
        return User.model_validate(user_row) if user_row else None

    def delete_session(self, token: str | None) -> None:
        if token:
            self.db.queries.delete_session(token_hash=self.token_hash(token))

    def delete_user_sessions(self, user_id: int) -> None:
        self.db.queries.delete_user_sessions(user_id=user_id)

    def create_reset(self, user_id: int) -> str:
        now = self.clock.now()
        token = self.new_token()
        with self.db.transaction():
            self.db.queries.invalidate_user_resets(user_id=user_id, now=now)
            self.db.queries.create_reset(
                user_id=user_id,
                token_hash=self.token_hash(token),
                created_at=now,
                expires_at=now + self.settings.reset_ttl,
            )
            self.db.queries.delete_expired_resets(now=now)
        return token

    def reset_by_token(self, token: str) -> PasswordReset | None:
        row = self.db.queries.reset_by_hash(token_hash=self.token_hash(token))
        if row is None:
            return None

        reset = PasswordReset.model_validate(row)
        if reset.used_at is not None or reset.expires_at <= self.clock.now():
            return None
        return reset

    def reset_password(self, reset: PasswordReset, password: str) -> bool:
        password_hash = self.hash_password(password)
        now = self.clock.now()
        with self.db.transaction():
            consumed = self.db.queries.consume_reset(
                reset_id=reset.id,
                used_at=now,
                now=now,
            )
            if consumed != 1:
                return False
            self.db.queries.invalidate_user_resets(user_id=reset.user_id, now=now)
            self.db.queries.update_user_password(
                user_id=reset.user_id,
                password_hash=password_hash,
            )
            self.db.queries.delete_user_sessions(user_id=reset.user_id)
        return True


__all__ = ["AuthService", "IntegrityError"]
