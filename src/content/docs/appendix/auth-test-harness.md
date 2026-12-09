---
title: Auth test harness
description: The helpers that make signup, login, CSRF, and two-user tests short.
---

An auth test spends most of its lines on setup: sign up, log in, fetch a CSRF
token, keep the cookie. A small harness moves that setup out of each test and
keeps the assertion visible.

## The helpers

| Helper | Purpose |
|---|---|
| `signup(client, email, password)` | fetch the form, post it, return the response |
| `login(client, email, password)` | fetch the login form, post it |
| `auth_client(client, email)` | sign up and log in |
| `get_csrf(client, path)` | fetch a page and read the hidden token |
| `csrf_token(html)` | parse a token from HTML |
| `post_form(client, path, data, page)` | post with the token from a page |
| `reset_token_from_mail(mailer)` | pull the link out of the recorded message |

## The CSRF parser

The token is a hidden input. A small `HTMLParser` finds it without a third-party
dependency:

```python title="tests/conftest.py"
class _CSRFExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.token: str | None = None

    def handle_starttag(self, tag, attrs) -> None:
        if tag != "input":
            return
        values = dict(attrs)
        if values.get("name") == "csrf_token":
            self.token = values.get("value")
```

The parser does not depend on attribute order. A regular expression would be
shorter but more fragile.

## A test with the harness

```python title="tests/test_auth.py"
def test_forgot_password_sends_a_link(client, mailer) -> None:
    signup(client)
    response = post_form(
        client,
        "/forgot-password",
        {"email": "ada@example.com"},
        page="/forgot-password",
    )

    assert response.status_code == 200
    assert mailer.last is not None
    assert "/reset-password/" in mailer.last.body
```

The test says what matters: a generic response and a message with a link. The
form fetch, token, and cookie are the harness's job.

## Two users

A second client is a second browser:

```python title="tests/test_auth.py"
other = app.test_client()
auth_client(other, "grace@example.com")
```

The same app and database serve both clients. The test can prove that one
client's task is invisible to the other, and that a foreign id returns `404`.

## Rate limits

Use a distinct client address for a rate-limit test so another test's attempts
do not count:

```python
client.post(
    "/login",
    data=form,
    environ_base={"REMOTE_ADDR": "203.0.113.99"},
)
```

The limiter key includes the address. A test that does not set one uses the
default test address and can collide with another test in the same app.

## Time

Expiry and rate-limit windows use a fake clock:

```python
clock.advance(settings.session_ttl + 1)
```

No test sleeps. The clock is injected into the auth service and the limiter at
app creation.

## Passwords

Production uses Argon2 defaults. Tests use a fast hasher:

```python
PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1)
```

The PHC prefix is still `$argon2id$`, so a test can assert the algorithm without
paying the full cost on every signup.

Next: [the finished app](/learn-py-web/appendix/finished-app/).
