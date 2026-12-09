---
title: Sessions and login
description: Store opaque tokens hashed in SQLite, set a safe cookie, and rotate on login.
---

A session is how the server remembers a signed-in person between requests. The
browser holds a cookie; the server holds the record. The cookie is an opaque
token, not an email or a user id. If the cookie leaks, it can be revoked.

We store only a hash of the token. A database leak does not hand an attacker a
working session.

## New words

| Word | Meaning |
| --- | --- |
| session | a server-side record of a signed-in person |
| opaque token | a random value with no meaning beyond its lookup |
| token hash | a one-way fingerprint stored at rest |
| rotation | replacing a session token on login |
| `HttpOnly` | a cookie hidden from JavaScript |
| `SameSite` | a cookie rule that limits cross-site sends |
| session fixation | an attacker planting a known session token |

## The schema

<!-- verify: auth:src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS sessions (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
```

The unique token hash is the lookup key. The expiry is an integer second. The
foreign key cascades when a user is deleted.

## Create a session

<!-- verify: auth:src/todo_web/auth.py -->
```python title="src/todo_web/auth.py"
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
```

`new_token` uses `secrets.token_urlsafe(32)`. The raw token goes to the cookie;
the hash goes to SQLite. The cleanup deletes sessions that expired while the app
was not running.

## Look up a session

<!-- verify: auth:src/todo_web/auth.py -->
```python title="src/todo_web/auth.py"
token_hash = self.token_hash(token)
row = self.db.queries.session_by_hash(token_hash=token_hash)
if row is None:
    return None

session = Session.model_validate(row)
if session.expires_at <= self.clock.now():
    self.db.queries.delete_session(token_hash=token_hash)
    return None
```

An expired session is deleted and treated as anonymous. The cookie is cleared by
the response hook, so the browser stops sending a dead token.

## The cookie

```python title="src/todo_web/security.py"
response.set_cookie(
    settings.session_cookie_name,
    token,
    max_age=settings.session_ttl,
    httponly=True,
    samesite="Lax",
    secure=settings.secure_cookies,
    path="/",
)
```

`HttpOnly` keeps JavaScript away from the value. `SameSite=Lax` sends it on
top-level navigation but not on most cross-site form posts. `Secure` is on in
production. In production the name becomes `__Host-session`, which requires
`Secure`, `Path=/`, and no `Domain`.

## Login and rotation

Login creates a fresh session and deletes any session token the request already
carried. That makes session fixation impossible: the attacker cannot choose the
token the server will trust after login.

```python title="src/todo_web/web.py"
old_token = session_token()
if old_token:
    get_auth().delete_session(old_token)

token = get_auth().create_session(user.id)
g.user = user
g.session_token = token
rotate_csrf(get_auth().token_hash(token))
```

The CSRF token is bound to the new session hash, so it rotates at the same time.

## The behavior

```python title="tests/test_auth.py"
def test_login_sets_a_session_cookie(client) -> None:
    signup(client)
    response = login(client)

    assert response.status_code == 303
    cookie = response.headers.get("Set-Cookie", "")
    assert "session=" in cookie
    assert "HttpOnly" in cookie
    assert "SameSite=Lax" in cookie
    assert client.get("/").status_code == 200
```

```python title="tests/test_auth.py"
def test_login_rotates_the_session_cookie(client) -> None:
    auth_client(client)
    first = client.get_cookie("session")

    token = csrf_token(client.get("/").text)
    client.post("/login", data={"email": "ada@example.com", "password": PASSWORD, "csrf_token": token})

    second = client.get_cookie("session")
    assert first.value != second.value
```

## If something went wrong

**The cookie is not sent back**: `Secure` is on while the site is HTTP, or the
cookie name has a `__Host-` prefix without HTTPS.

**The session is not found after restart**: the database path changed. The
session lives in SQLite, not in process memory.

**A login does not rotate**: the old token is not deleted before the new one is
created, or the response is cached.

## Save this step

```console
$ git add src/todo_web/auth.py src/todo_web/security.py src/todo_web/web.py src/todo_web/sql tests
$ git commit -m "Add sessions and login"
```

Next, a forgotten password needs a single-use way back in.

Next: [password reset](/learn-py-web/part-6/password-reset/).
