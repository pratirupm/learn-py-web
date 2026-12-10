---
title: Passwords and signup
description: Hash with Argon2id, keep hashing off the event loop, and sign users up.
---

Passwords are never stored. Argon2id hashes them with a salt, and the hash is
what the database keeps.

## New words

| Word | Meaning |
| --- | --- |
| hash | a one-way fingerprint of data |
| salt | random data mixed into a hash so equal passwords differ |
| Argon2id | the password hashing function this app uses |
| threadpool | worker threads used to run blocking code without blocking the loop |

## Hash and verify

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
    async def hash_password(self, password: str) -> str:
        return await run_in_threadpool(self.hasher.hash, password)

    async def verify_password(self, password_hash: str, password: str) -> bool:
        try:
            return await run_in_threadpool(self.hasher.verify, password_hash, password)
        except (VerificationError, InvalidHashError):
            return False
```

Argon2 is CPU-bound. Running it in the threadpool keeps the event loop free for
other requests. The `except` list is parenthesized so it works on every Python
version.

## Signup

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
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
```

The unique constraint is the final guard. Two requests can race between the
SELECT and the INSERT; the database settles it, and the route returns the same
generic response.

## Password policy

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
    def validate_password(self, password: str) -> None:
        if len(password) < MIN_PASSWORD_LEN:
            raise InvalidInput(
                {"password": f"Password must be at least {MIN_PASSWORD_LEN} characters."}
            )
```

`MIN_PASSWORD_LEN` is 12. A passphrase is fine. The message names the rule.

## The test

<!-- verify: tests/test_web_auth.py -->
```python title="tests/test_web_auth.py"
async def test_signup_form_errors(client) -> None:
    token = await _token(client)
    response = await client.post(
        "/signup",
        data={"email": "not-an-email", "password": "short", "csrf_token": token},
    )
    assert response.status_code == 422
    assert "Enter a valid email address." in response.text
    assert "Password must be at least 12 characters." in response.text
```

```console
$ uv run pytest tests/test_web_auth.py -q
..........                                                               [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Hash passwords and validate signup"
```

Next, sessions keep a signed-in person signed in.

## Why the threadpool

Argon2 is deliberately slow. It uses memory and CPU, and it does that on
purpose. If the hash runs directly inside an async view, every other request on
the event loop waits for it.

`run_in_threadpool` moves the blocking call to a worker thread. The loop can
answer other requests while the hash runs.

## Check yourself

Time a login with a known email and a wrong password, then an unknown email. The
two should be close. The dummy hash makes the unknown path do real work. If the
unknown path returns immediately, the timing difference is a hint.

This narrows the gap; it does not close it. Network noise is larger than the
remaining difference for most attackers, but the code is honest about the limit.

The password length check runs before the hash. A weak password never reaches Argon2, so the expensive path is reserved for input that can become an account.

Next: [Sessions and login](/learn-py-web/part-5/sessions-and-login/).
