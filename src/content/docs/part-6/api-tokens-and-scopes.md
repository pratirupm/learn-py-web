---
title: API tokens and scopes
description: Give scripts a bearer token, store only its hash, and limit what it can do.
---

The web uses a session cookie. Scripts need a token they can send in an
`Authorization` header. The token is stored hashed and carries scopes.

## New words

| Word | Meaning |
| --- | --- |
| bearer token | a token sent as `Authorization: Bearer ...` |
| scope | a permission attached to a token |
| revoke | make a token stop working |
| last used | the last time a token authenticated a request |

## The token table

<!-- verify: migrations/versions/0005_api_tokens.py -->
```python title="migrations/versions/0005_api_tokens.py"
def upgrade() -> None:
    op.create_table(
        "api_tokens",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("scopes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.Integer(), nullable=True),
        sa.Column("last_used_at", sa.Integer(), nullable=True),
    )
    op.create_index("api_tokens_token_hash", "api_tokens", ["token_hash"])
```

The raw token is never stored. `token_hash` is unique, so a duplicate token is
impossible.

## Create and verify

<!-- verify: src/todo_web/services/tokens.py -->
```python title="src/todo_web/services/tokens.py"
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
```

`create` returns the raw token once. The caller shows it to the user and never
sees it again.

<!-- verify: src/todo_web/services/tokens.py -->
```python title="src/todo_web/services/tokens.py"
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
```

Expired tokens fail. A successful use updates `last_used_at`.

## The API dependency

<!-- verify: src/todo_web/api/routes.py -->
```python title="src/todo_web/api/routes.py"
async def api_principal(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    authorization: Annotated[str | None, Header()] = None,
) -> ApiPrincipal:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    tokens: TokenService = request.app.state.tokens
    principal = await tokens.verify(session, authorization.removeprefix("Bearer ").strip())
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal
```

A missing or bad token is 401. A valid token without the needed scope is 403,
handled by `principal.require("todos:write")` in the route.

## The token page

The MPA has a `/tokens` page. It creates a token, shows the raw value once, lists
the existing tokens, and revokes them. The raw value is never put in a URL or a
log.

## The test

<!-- verify: tests/test_tokens_web.py -->
```python title="tests/test_tokens_web.py"
async def test_create_list_and_revoke_token(auth_client, api_client) -> None:
    page = await auth_client.get("/tokens")
    assert page.status_code == 200
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tokens", data={"name": "script", "write": "1", "csrf_token": token}
    )
    assert response.status_code == 200
    assert "Copy this token now." in response.text
```

```console
$ uv run pytest tests/test_tokens_web.py tests/test_api_tasks.py -q
.........                                                                [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Add API tokens and scopes"
```

Next, harden the browser edge.

## Why scopes

A token that can read does not need to write. A deploy script that checks status
should not be able to delete tasks. Scopes make that boundary explicit.

The route asks for `todos:read` or `todos:write`. A token without the scope gets
403 before the service runs. The token can be revoked without changing the
password.

## Check yourself

Create a read-only token and try to create a task. The API returns 403. Create a
write token and try again. It returns 201. Revoke the write token and repeat.
The API returns 401.

The status code tells you which check failed: authentication or authorization.

The token page is a normal MPA page, protected by the session and CSRF. The raw token is never stored in a cookie or a URL. If the user loses it, they create a new one.

Next: [Hardening the browser edge](/learn-py-web/part-6/hardening-the-browser-edge/).
