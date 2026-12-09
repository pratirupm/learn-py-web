---
title: Password reset
description: Send a single-use link, store only its hash, and invalidate sessions on reset.
---

A password reset is a temporary key to an account. Treat it like one. The token
is random, stored hashed, expires quickly, works once, and is never written to a
production log.

The development mailer prints the link to the console. The tests use a recording
mailer and inspect the link. A real email provider is an operations choice, not
a feature of this app.

## New words

| Word | Meaning |
| --- | --- |
| reset token | a random value that proves access to an email address |
| expiry | the time after which a token is refused |
| single use | the token cannot be replayed |
| enumeration | learning whether an account exists from a response |
| mailer | the code that sends the reset link |

## The schema

<!-- verify: auth:src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS password_resets (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,
    used_at    INTEGER
);
```

`used_at` is `NULL` until the token is consumed. A used token is refused even if
it has not expired. The unique hash prevents two identical tokens from existing.

## Create a token

<!-- verify: auth:src/todo_web/auth.py -->
```python title="src/todo_web/auth.py"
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
```

The raw token goes in the email. The hash goes in the database. Issuing a new
token invalidates older unused tokens for that user. The token lifetime is one
hour by default.

## The forgot route

The route always renders the same message, whether the email exists or not:

```python title="src/todo_web/web.py"
user = get_auth().user_by_email(form.email)
if user is not None:
    token = get_auth().create_reset(user.id)
    link = f"{settings.base_url.rstrip('/')}/reset-password/{token}"
    get_mailer().send(user.email, "Reset your password", f"Open this link:\n\n{link}\n")

return str(message_page("Check your email", "If that email is registered, a reset link has been sent."))
```

The unknown-email path sends nothing but returns the same page. The body is not
an oracle; timing can still differ because the development mailer is synchronous,
so a real deployment should queue the send.

## The reset route

The GET checks the token before rendering the form. The POST checks it again,
then validates the new password:

```python title="src/todo_web/web.py"
@bp.post("/reset-password/<token>")
def reset_post(token: str) -> ResponseReturnValue:
    ...
    reset = get_auth().reset_by_token(token)
    if reset is None:
        raise BadRequest("Invalid or expired reset link.")

    try:
        form = ResetForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return str(reset_page(token, csrf_token(), errors=form_errors(exc))), 422

    if not get_auth().reset_password(reset, form.password.get_secret_value()):
        raise BadRequest("Invalid or expired reset link.")
    ...
    response = redirect(url_for("web.login"), code=303)
    clear_session_cookie(response)
    return response
```

`reset_password` consumes the token, updates the hash, and deletes every
session for that user inside one transaction. A second use finds the token
consumed and returns `400`. If someone had a stolen session, the reset ends it.

## The behavior

```python title="tests/test_auth.py"
def test_reset_password_changes_the_password(client, mailer) -> None:
    signup(client)
    post_form(client, "/forgot-password", {"email": "ada@example.com"}, page="/forgot-password")
    token = reset_token_from_mail(mailer)

    response = post_form(
        client,
        f"/reset-password/{token}",
        {"password": "a brand new passphrase"},
        page=f"/reset-password/{token}",
    )
    assert response.status_code == 303

    assert login(client, password=PASSWORD).status_code == 422
    assert login(client, password="a brand new passphrase").status_code == 303
```

The test proves the old password stops working and the new one works. Another
test opens the link twice; the second open returns `400`.

## The mailer

`ConsoleMailer` prints the link only when development mode is on. `RecordingMailer`
keeps messages in a list. A production deployment would replace the console
mailer with a real provider and would not log the link.

## If something went wrong

**The reset link returns `400` immediately**: the token is expired, used, or
malformed. Create a fresh one.

**The link points at the wrong host**: `BASE_URL` is missing or has a trailing
slash that is not removed.

**The old password still works**: the update did not commit, or the route
hashed a different value than the one submitted.

## Save this step

```console
$ git add src/todo_web/auth.py src/todo_web/mailer.py src/todo_web/sql tests
$ git commit -m "Add password reset"
```

Next, every query must respect the owner.

Next: [your todos](/learn-py-web/part-6/your-todos/).
