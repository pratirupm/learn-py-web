"""Bearer tokens for the JSON API."""

from __future__ import annotations

import time
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from ..errors import Forbidden
from ..models import User
from ..queries import QUERIES
from ..security import hash_token, new_token


@dataclass(frozen=True)
class ApiPrincipal:
    user: User
    scopes: frozenset[str]
    token_id: int

    def require(self, scope: str) -> None:
        if scope not in self.scopes:
            raise Forbidden(f"This token needs the {scope} scope.")


class TokenService:
    async def create(
        self,
        session: AsyncSession,
        *,
        user_id: int,
        name: str,
        scopes: tuple[str, ...] = ("todos:read",),
        ttl_days: int | None = 30,
    ) -> str:
        raw = new_token("todo_")
        now = int(time.time())
        await QUERIES["create_token"].execute(
            session,
            user_id=user_id,
            name=name.strip() or "token",
            token_hash=hash_token(raw),
            scopes=" ".join(scopes),
            created_at=now,
            expires_at=(now + ttl_days * 86400) if ttl_days else None,
        )
        await session.commit()
        return raw

    async def verify(self, session: AsyncSession, raw: str | None) -> ApiPrincipal | None:
        if not raw:
            return None
        row = await QUERIES["token_user"].execute(session, token_hash=hash_token(raw))
        if row is None:
            return None
        if row["expires_at"] is not None and row["expires_at"] <= int(time.time()):
            return None
        user = User.model_validate(row)
        scopes = frozenset(str(row["scopes"]).split())
        await QUERIES["touch_token"].execute(
            session, token_id=row["token_id"], now=int(time.time())
        )
        await session.commit()
        return ApiPrincipal(user=user, scopes=scopes, token_id=row["token_id"])

    async def revoke(self, session: AsyncSession, *, user_id: int, token_id: int) -> None:
        await QUERIES["revoke_token"].execute(session, user_id=user_id, token_id=token_id)
        await session.commit()

    async def list_for_user(
        self, session: AsyncSession, *, user_id: int
    ) -> list[dict[str, object]]:
        rows = await QUERIES["list_tokens"].execute(session, user_id=user_id)
        return rows  # type: ignore[return-value]
