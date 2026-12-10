"""Password, signup, login, and reset rules."""

from __future__ import annotations

import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..config import Settings
from ..errors import Conflict, InvalidInput, Unauthorized
from ..models import User
from ..queries import QUERIES
from ..security import hash_token, new_token
from .mailer import Mailer

MIN_PASSWORD_LEN = 12


class AuthService:
    def __init__(self, settings: Settings, mailer: Mailer) -> None:
        self.settings = settings
        self.mailer = mailer
        self.hasher = PasswordHasher(
            time_cost=settings.argon2_time_cost,
            memory_cost=settings.argon2_memory_cost,
            parallelism=settings.argon2_parallelism,
        )
        self.dummy_hash = self.hasher.hash("not-a-real-password")

    async def hash_password(self, password: str) -> str:
        return await run_in_threadpool(self.hasher.hash, password)

    async def verify_password(self, password_hash: str, password: str) -> bool:
        try:
            return await run_in_threadpool(self.hasher.verify, password_hash, password)
        except (VerificationError, InvalidHashError):
            return False

    def validate_password(self, password: str) -> None:
        if len(password) < MIN_PASSWORD_LEN:
            raise InvalidInput(
                {"password": f"Password must be at least {MIN_PASSWORD_LEN} characters."}
            )

    @staticmethod
    def normalize_email(email: str) -> str:
        return email.strip().lower()

    async def signup(self, session: AsyncSession, *, email: str, password: str) -> User:
        email = self.normalize_email(email)
        self.validate_password(password)
        existing = await QUERIES["user_by_email"].execute(session, email=email)
        if existing is not None:
            raise Conflict("An account with that email already exists.")
        password_hash = await self.hash_password(password)
        try:
            row = await QUERIES["create_user"].execute(
                session,
                email=email,
                password_hash=password_hash,
                created_at=int(time.time()),
            )
            await session.commit()
        except IntegrityError as exc:
            await session.rollback()
            raise Conflict("An account with that email already exists.") from exc
        user = User.model_validate(row)
        await self._claim_legacy_tasks(session, user)
        return user

    async def _claim_legacy_tasks(self, session: AsyncSession, user: User) -> None:
        count = await QUERIES["real_user_count"].execute(session)
        if count != 1:
            return
        legacy = await QUERIES["legacy_user"].execute(session)
        if legacy is None:
            return
        await QUERIES["move_tasks"].execute(session, new_user_id=user.id, old_user_id=legacy["id"])
        await QUERIES["delete_user"].execute(session, user_id=legacy["id"])
        await session.commit()

    async def authenticate(
        self, session: AsyncSession, *, email: str, password: str
    ) -> User | None:
        email = self.normalize_email(email)
        row = await QUERIES["user_by_email"].execute(session, email=email)
        if row is None:
            await self.verify_password(self.dummy_hash, password)
            return None
        user = User.model_validate(row)
        if not await self.verify_password(user.password_hash, password):
            return None
        return user

    async def create_reset(self, session: AsyncSession, *, email: str) -> None:
        email = self.normalize_email(email)
        row = await QUERIES["user_by_email"].execute(session, email=email)
        if row is None:
            return
        user = User.model_validate(row)
        raw = new_token()
        now = int(time.time())
        await QUERIES["create_reset"].execute(
            session,
            user_id=user.id,
            token_hash=hash_token(raw),
            created_at=now,
            expires_at=now + self.settings.reset_ttl,
        )
        await session.commit()
        link = f"{self.settings.base_url.rstrip('/')}/reset-password/{raw}"
        self.mailer.send_password_reset(str(user.email), link)

    async def validate_reset(self, session: AsyncSession, raw: str) -> bool:
        row = await QUERIES["reset_by_hash"].execute(session, token_hash=hash_token(raw))
        if row is None:
            return False
        return row["used_at"] is None and row["expires_at"] > int(time.time())

    async def reset_password(self, session: AsyncSession, *, raw: str, password: str) -> None:
        self.validate_password(password)
        row = await QUERIES["reset_by_hash"].execute(session, token_hash=hash_token(raw))
        if row is None:
            raise Unauthorized("That reset link is invalid or has expired.")
        now = int(time.time())
        if row["used_at"] is not None or row["expires_at"] <= now:
            raise Unauthorized("That reset link is invalid or has expired.")
        password_hash = await self.hash_password(password)
        await QUERIES["update_password"].execute(
            session, user_id=row["id"], password_hash=password_hash
        )
        await QUERIES["use_reset"].execute(session, reset_id=row["reset_id"], used_at=now)
        await QUERIES["delete_user_sessions"].execute(session, user_id=row["id"])
        await session.commit()

    async def change_password(self, session: AsyncSession, *, user_id: int, password: str) -> None:
        self.validate_password(password)
        password_hash = await self.hash_password(password)
        await QUERIES["update_password"].execute(
            session, user_id=user_id, password_hash=password_hash
        )
        await session.commit()
