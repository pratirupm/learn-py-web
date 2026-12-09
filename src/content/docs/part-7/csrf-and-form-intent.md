---
title: CSRF and form intent
description: Sign a token, bind it to the session, and refuse a form without it.
---

A signed-in browser will send cookies for any request to your site, even one
started by another page. That is the cross-site request forgery problem. The
defense is a token the other page cannot guess or read: the server puts it in
the form, and checks it on the way back.

The app uses signed double-submit tokens bound to the session hash. The cookie
and the form field carry the same signed value. The signature stops a forger
from inventing a pair; the session hash stops a token from being reused in a
different session.

## New words

| Word | Meaning |
| --- | --- |
| CSRF | cross-site request forgery |
| double submit | the token appears in a cookie and a form field |
| signature | a value that proves the token came from the server |
| binding | the token includes the session it belongs to |
| constant-time compare | a comparison that does not leak matching prefixes |
| itsdangerous | a library that signs values with a secret key |
| serializer | the object that creates and checks signed values |

## The token

`itsdangerous` signs the payload with the app's secret key:

```python title="src/todo_web/security.py"
class CSRF:
    def __init__(self, secret_key: str, max_age: int) -> None:
        self.serializer = URLSafeTimedSerializer(secret_key, salt="csrf")
        self.max_age = max_age

    def issue(self, sid: str) -> str:
        return self.serializer.dumps({"sid": sid})

    def validate(self, cookie: str | None, form: str | None, sid: str) -> bool:
        if not cookie or not form:
            return False
        if not hmac.compare_digest(cookie, form):
            return False
        try:
            payload = self.serializer.loads(form, max_age=self.max_age)
        except BadSignature:
            return False
        return payload.get("sid") == sid
```

`sid` is the hash of the session token for a signed-in request, and `"anon"` for
a login or signup form. A token issued for one session cannot be used in
another.

## The request hook

The check runs before any view parses the form:

```python title="src/todo_web/security.py"
if request.method in {"GET", "HEAD", "OPTIONS"}:
    if existing and csrf.validate(existing, existing, sid):
        g.csrf_token = existing
    else:
        g.csrf_token = csrf.issue(sid)
    return

form_token = request.form.get("csrf_token", "")
if not csrf.validate(existing, form_token, sid):
    raise Forbidden("Invalid form token.")
g.csrf_token = form_token
```

A missing, forged, mismatched, expired, or empty token becomes `403`. The form
validator never sees the request, so a bad token cannot turn into a `422`.

## The form field

Every POST form includes the hidden field:

```python title="src/todo_web/components/layout.py"
def csrf_input(token: str) -> BaseElement:
    return input(type="hidden", name="csrf_token", value=token)
```

The pages pass `csrf_token()` into the component. The logout form in the header,
the delete confirmation form, and the create/update forms all use the same
helper. A form without the field is a bug, and the test suite looks for it.

## The cookie

The response hook sets the cookie when the value changes:

```python title="src/todo_web/security.py"
response.set_cookie(
    settings.csrf_cookie_name,
    token,
    max_age=settings.csrf_max_age,
    httponly=True,
    samesite="Lax",
    secure=settings.secure_cookies,
    path="/",
)
```

`HttpOnly` is safe because the server reads the cookie; no JavaScript needs it.
The token rotates on login and logout.

## The behavior

A form without a token is refused:

```python title="tests/test_auth.py"
def test_signup_requires_csrf(client, db) -> None:
    response = client.post(
        "/signup",
        data={"email": "ada@example.com", "password": PASSWORD},
    )

    assert response.status_code == 403
    assert db.queries.user_by_email(email="ada@example.com") is None
```

A forged token and an empty token are refused for the same reason. The valid
token from the page still works.

## If something went wrong

**Every POST returns `403`**: the form is missing the hidden field, or the
cookie is not being sent. Check the browser's cookie list and the HTML.

**The token stops working after login**: that is expected; the session hash
changed and the token rotated. Reload the page.

**A test client gets `403` after a redirect**: fetch the page again; the test
must read the new token from the new form.

## Save this step

```console
$ git add src/todo_web/security.py src/todo_web/components tests
$ git commit -m "Require CSRF tokens"
```

Next, harden the browser edge with headers, cookies, and rate limits.

Next: [hardening the browser edge](/learn-py-web/part-7/hardening-the-browser-edge/).
