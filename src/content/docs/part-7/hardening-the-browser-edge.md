---
title: Hardening the browser edge
description: Add security headers, tight cookies, request limits, and rate limiting.
---

The app now has accounts, sessions, CSRF, and ownership. This page adds the
controls that sit around every response and every repeated request: headers that
tell the browser what not to do, cookies that stay out of reach, request limits
that stop a huge body, and rate limits that make guessing expensive.

None of these replace the earlier controls. They are layers. A missed check in
one place is less likely to become a full compromise.

## New words

| Word | Meaning |
| --- | --- |
| CSP | Content Security Policy: rules for what a page may load |
| HSTS | a header that tells a browser to use HTTPS |
| `nosniff` | a header that stops MIME-type guessing |
| frame-ancestors | a CSP rule that stops the page being framed |
| rate limit | a cap on attempts in a time window |
| retry-after | a header that says when to try again |

## Security headers

```python title="src/todo_web/security.py"
response.headers["X-Content-Type-Options"] = "nosniff"
response.headers["Referrer-Policy"] = (
    "no-referrer"
    if request.path.startswith("/reset-password/")
    else "same-origin"
)
response.headers["X-Frame-Options"] = "DENY"
response.headers["Content-Security-Policy"] = (
    "default-src 'self'; script-src 'self'; style-src 'self'; "
    "font-src 'self'; img-src 'self' data:; form-action 'self'; "
    "frame-ancestors 'none'; base-uri 'none'"
)
if settings.secure_cookies or settings.base_url.startswith("https://"):
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
```

The CSS, font, and both scripts are served from the same origin, so
`style-src 'self'`, `script-src 'self'`, and `font-src 'self'` work without an
inline exception. The theme boot script is an external file for exactly this
reason; inline script would need a nonce or hash. Reset pages use `no-referrer`
so the token in their URL is not sent to a same-origin static request or proxy
log. HSTS appears when the app is configured for HTTPS; on a local HTTP server
it would be wrong.

## Cookies

The session and CSRF cookies use `HttpOnly`, `SameSite=Lax`, `Path=/`, and
`Secure` in production. In production the names become `__Host-session` and
`__Host-csrf`. The `__Host-` prefix requires HTTPS, `Path=/`, and no `Domain`,
which prevents a sibling subdomain from setting the cookie.

## Request limits

Flask refuses a body larger than `MAX_CONTENT_LENGTH` before the view runs. A
`413` handler returns a small page instead of a traceback. The form limits are
small too: `MAX_FORM_MEMORY_SIZE` and `MAX_FORM_PARTS` stop a form with too many
fields.

```python title="src/todo_web/__init__.py"
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
app.config["MAX_FORM_MEMORY_SIZE"] = 16 * 1024
app.config["MAX_FORM_PARTS"] = 100
```

A todo title is at most 200 characters. A 16 KiB body is generous for every form
in the app.

## Rate limits

```python title="src/todo_web/security.py"
class RateLimiter:
    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def retry_after(self, key: str, limit: int, window: int) -> int:
        now = self.clock.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window:
                hits.popleft()
            if len(hits) >= limit:
                return max(1, math.ceil(hits[0] + window - now))
            hits.append(now)
            return 0
```

The lock makes the deque safe across request threads. The key includes the
client address and, for login, the normalized email. A blocked call raises
`RateLimited`, and the error handler sets `Retry-After`. Behind a proxy, set
`TRUST_PROXY=true` only when the proxy overwrites `X-Forwarded-For`; otherwise
every client shares the proxy address and the limits become global.

| Action | Limit | Window |
|---|---:|---|
| Login (per email) | 5 | fifteen minutes |
| Login (per address) | 20 | fifteen minutes |
| Signup | 5 | one hour |
| Forgot password | 5 | one hour |
| Reset | 10 | one hour |

The counters live in one process. The per-address login limit stops a stream of
unique emails from turning the Argon2 cost into a denial-of-service lever. A
multi-process deployment needs a shared store; the security review names that
as residual risk.

## The behavior

```python title="tests/test_auth.py"
def test_login_rate_limit(client) -> None:
    signup(client)

    for _ in range(5):
        assert login(client, password="wrong", ip="203.0.113.99").status_code == 422

    response = login(client, password="wrong", ip="203.0.113.99")
    assert response.status_code == 429
    assert response.headers["Retry-After"]
```

Another test checks the headers on a normal page, and another checks that HSTS
appears only with the HTTPS settings. The `413` test sends a body larger than the
limit and expects the small error page.

## If something went wrong

**The CSS stops loading after CSP**: the policy and the static URL differ. Keep
Bootstrap and the theme on the same origin and allow `style-src 'self'`.

**The theme toggle or password reveal stops working**: `script-src 'self'` is
missing, or the script is inline. Serve both scripts as local files.

**A login is `429` during development**: the limiter counts attempts from the
same address and email. Wait for the window or use a test clock.

**A secure cookie is missing in the browser**: the site is HTTP, or the cookie
name uses `__Host-` without HTTPS.

## Save this step

```console
$ git add src/todo_web/security.py src/todo_web/config.py src/todo_web/__init__.py tests
$ git commit -m "Harden responses and rate limits"
```

Next, turn the controls into a review with evidence.

Next: [a security review](/learn-py-web/part-7/a-security-review/).
