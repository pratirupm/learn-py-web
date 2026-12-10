---
title: CSRF and form intent
description: Use a signed double-submit cookie and a hidden form field.
---

A session cookie authenticates the browser. CSRF makes sure the request came
from a form this site rendered, not a form on another site.

## New words

| Word | Meaning |
| --- | --- |
| CSRF | cross-site request forgery |
| double submit | the same token appears in a cookie and a form field |
| signed token | a value with a tamper-evident signature |
| SameSite | a cookie rule that limits cross-site sends |

## The CSRF helper

<!-- verify: src/todo_web/security.py -->
```python title="src/todo_web/security.py"
class CSRF:
    def __init__(self, secret: str) -> None:
        self.serializer = URLSafeTimedSerializer(secret, salt="todo-csrf")

    def new(self) -> str:
        return self.serializer.dumps(secrets.token_urlsafe(16))

    def valid_signature(self, token: str | None) -> bool:
        if not token:
            return False
        try:
            self.serializer.loads(token, max_age=CSRF_TTL)
        except BadSignature:
            return False
        return True

    def validate(self, cookie: str | None, form: str | None) -> bool:
        if not cookie or not form:
            return False
        if not hmac.compare_digest(cookie, form):
            return False
        return self.valid_signature(form)
```

The token is random, signed, and compared in constant time. An attacker cannot
read the cookie from another origin, so they cannot put the same value in a
form.

## The middleware

<!-- verify: src/todo_web/security.py -->
```python title="src/todo_web/security.py"
class CSRFMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp, csrf: CSRF, *, secure_cookies: bool) -> None:
        super().__init__(app)
        self.csrf = csrf
        self.secure_cookies = secure_cookies

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        token = request.cookies.get("csrf")
        fresh = not self.csrf.valid_signature(token)
        if fresh:
            token = self.csrf.new()
        request.state.csrf_token = token
        response = await call_next(request)
        if fresh and token is not None:
            response.set_cookie(
                "csrf",
                token,
                httponly=True,
                samesite="lax",
                secure=self.secure_cookies,
                max_age=CSRF_TTL,
            )
        return response
```

Every request gets a token. A page renders it in a hidden input. A POST compares
the input with the cookie.

## The test

<!-- verify: tests/test_security.py -->
```python title="tests/test_security.py"
async def test_csrf_cookie_is_set_and_form_matches(client) -> None:
    page = await client.get("/login")
    token = csrf_from(page.text)
    assert token in client.cookies.get("csrf")
    response = await client.post(
        "/login",
        data={"email": "ada@example.com", "password": "x", "csrf_token": "forged"},
    )
    assert response.status_code == 403
```

The forged form is rejected before the password check. The cookie alone is not
enough; the form must carry the matching value.

## Save this step

```console
$ git add .
$ git commit -m "Require CSRF tokens on forms"
```

Next, password reset uses single-use tokens.

## Why SameSite is not enough

`SameSite=Lax` blocks most cross-site form posts, but it is a browser setting,
not a guarantee. Older browsers, subdomains, and some redirect flows can still
send a cookie. The signed token is a server-side check that does not depend on
the browser.

The token is in a cookie and in the form. An attacker on another origin cannot
read the cookie, so they cannot copy the value into their form.

## Check yourself

Remove the hidden CSRF input from a form and submit it. The server returns 403
before the service runs. Then change only the cookie and submit again. The
mismatch is also 403. Both halves of the double submit matter.

The cookie is `HttpOnly`, so the page cannot read it with JavaScript. The token in the form is the only copy the browser sends back. That is why the server compares the two values.

Next: [Password reset](/learn-py-web/part-5/password-reset/).
