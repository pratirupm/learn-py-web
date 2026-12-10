---
title: Password reset
description: Send a single-use link, store only the hash, and keep the response generic.
---

A reset link is a one-time secret. The database stores its hash, not the link.

## New words

| Word | Meaning |
| --- | --- |
| reset token | a random value that allows one password change |
| single-use | the token stops working after one successful reset |
| enumeration | learning which email addresses have accounts |
| mailer | the seam that sends the reset link |

## Create the reset

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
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
```

An unknown email returns silently. The route always shows the same message, so
the response cannot be used to enumerate accounts.

## Use the reset

<!-- verify: src/todo_web/services/auth.py -->
```python title="src/todo_web/services/auth.py"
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
```

The password changes, the reset is marked used, and every session is deleted.
A stolen session cannot survive a reset.

## The test

<!-- verify: tests/test_web_auth.py -->
```python title="tests/test_web_auth.py"
async def test_reset_link_is_single_use(client, mailer) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/forgot-password")
    await client.post(
        "/forgot-password",
        data={"email": "ada@example.com", "csrf_token": token},
    )
    raw = mailer.messages[0][1].rsplit("/", 1)[-1]
    page = await client.get(f"/reset-password/{raw}")
    token = csrf_from(page.text)
    assert (
        await client.post(
            f"/reset-password/{raw}",
            data={"password": "a new correct horse battery", "csrf_token": token},
        )
    ).status_code == 303
    assert (await client.get(f"/reset-password/{raw}")).status_code == 400
```

The fake mailer captures the link. The test uses it once and proves the second
visit fails.

## Save this step

```console
$ git add .
$ git commit -m "Add single-use password reset"
```

Next, every query enforces ownership.

## No enumeration

The forgot-password page shows the same message for a known and an unknown
email. The login page shows the same message for a wrong password and an
unknown account. An attacker cannot use the form to learn who has an account.

The cost is a little less feedback for a real person. That is the correct
trade-off for a public login page.

## Check yourself

Request a reset for a known and an unknown email. The two responses should look
the same. Then use the known link once. The second use returns the same invalid
message as a made-up token.

That equality is the security property. A different message for a known email
or a used token leaks information.

The link is built from `BASE_URL`, not from the request host. A forged Host header cannot change the domain in the email. In production, `BASE_URL` is the public HTTPS origin.

The reset token has a short lifetime. The `reset_ttl` setting controls it, and the token is rejected after it expires even if the row is still in the table.

Next: [Your tasks](/learn-py-web/part-5/your-todos/).
