---
title: Sessions and login
description: Store opaque session tokens hashed, set cookie flags, and rotate on login.
---

A session is a random token in a cookie. The database stores only its hash. A
stolen database cannot be turned into a working session.

## New words

| Word | Meaning |
| --- | --- |
| session | the record that ties a browser to a user |
| opaque token | a random value with no readable information inside |
| rotation | issuing a new session on login to block fixation |
| cookie flags | settings such as HttpOnly, Secure, and SameSite |

## The session service

<!-- verify: src/todo_web/services/sessions.py -->
```python title="src/todo_web/services/sessions.py"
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
```

The raw token goes to the browser. Only `sha256(raw)` goes to the database. The
session query joins the user and checks the expiry in one statement.

## The login route

<!-- verify: src/todo_web/web/routes.py -->
```python title="src/todo_web/web/routes.py"
    user = await auth.authenticate(
        session, email=str(form.email), password=form.password.get_secret_value()
    )
    if user is None:
        return _html(
            auth_pages.login_page(
                request.state.csrf_token,
                {"form": "Email or password is incorrect."},
                email=email,
            ),
            401,
        )
    sessions: SessionService = request.app.state.sessions
    await sessions.delete(session, request.cookies.get("session"))
    raw = await sessions.create(session, user_id=user.id)
    response = RedirectResponse(_safe_next(next), status_code=303)
    _set_session(response, request, raw)
    return response
```

The old session is deleted and a new one is created. That is session rotation.
The cookie is set in `_set_session`:

<!-- verify: src/todo_web/web/routes.py -->
```python title="src/todo_web/web/routes.py"
def _set_session(response: RedirectResponse, request: Request, raw: str) -> None:
    settings = request.app.state.settings
    response.set_cookie(
        "session",
        raw,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        max_age=settings.session_ttl,
        path="/",
    )
```

`HttpOnly` keeps JavaScript away. `SameSite=Lax` blocks most cross-site form
posts. `Secure` is on in production, where the site is HTTPS.

## The test

<!-- verify: tests/test_web_auth.py -->
```python title="tests/test_web_auth.py"
async def test_signup_login_logout(client, db_session) -> None:
    token = await _token(client)
    response = await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login?notice=created"

    token = await _token(client, "/login")
    response = await client.post(
        "/login",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/tasks"
    assert "session" in response.cookies
```

The test checks the redirect, the cookie, and the next page. A login that only
returns 200 is not enough.

## Save this step

```console
$ git add .
$ git commit -m "Add server-side sessions and login"
```

Next, CSRF protects the forms that use those cookies.

## Why hash the token

A session token is like a password. If the database leaks, a raw token lets the
attacker log in as every user. Storing only the hash means a leaked row cannot
be replayed.

The lookup hashes the cookie value and compares the hash. The raw value exists
only in the browser's cookie.

## Check yourself

Log in, copy the session cookie, log out, and replay the cookie. The replayed
cookie is rejected because the session row is gone. Log in again and confirm you
get a different value. That is rotation.

The session table has an expiry column, and the query checks it. An expired row is ignored even if it has not been cleaned up yet. A periodic delete can remove old rows later.

Next: [CSRF and form intent](/learn-py-web/part-5/csrf-and-form-intent/).
