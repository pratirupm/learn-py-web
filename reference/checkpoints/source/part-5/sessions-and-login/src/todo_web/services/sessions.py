"""Server-side sessions."""

from __future__ import annotations

import time

from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings
from ..models import User
from ..queries import QUERIES
from ..security import hash_token, new_token


class SessionService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def create(self, session: AsyncSession, *, user_id: int) -> str:
        raw = new_token()
        now = int(time.time())
        await QUERIES["create_session"].execute(
            session,
            user_id=user_id,
            token_hash=hash_token(raw),
            created_at=now,
            expires_at=now + self.settings.session_ttl,
        )
        await session.commit()
        return raw

    async def get_user(self, session: AsyncSession, raw: str | None) -> User | None:
        if not raw:
            return None
        row = await QUERIES["session_user"].execute(
            session, token_hash=hash_token(raw), now=int(time.time())
        )
        return User.model_validate(row) if row is not None else None

    async def delete(self, session: AsyncSession, raw: str | None) -> None:
        if not raw:
            return
        await QUERIES["delete_session"].execute(session, token_hash=hash_token(raw))
        await session.commit()

    async def delete_for_user(self, session: AsyncSession, *, user_id: int) -> None:
        await QUERIES["delete_user_sessions"].execute(session, user_id=user_id)
        await session.commit()
