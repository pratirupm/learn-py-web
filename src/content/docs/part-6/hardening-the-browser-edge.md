---
title: Hardening the browser edge
description: Send security headers, limit login attempts, and trust proxies carefully.
---

The app already escapes HTML, hashes passwords, and checks CSRF. The browser
edge adds headers, rate limits, and a correct view of the client address.

## New words

| Word | Meaning |
| --- | --- |
| CSP | Content Security Policy, a list of allowed sources |
| HSTS | a header that tells browsers to use HTTPS |
| rate limit | a cap on attempts in a time window |
| trusted proxy | a proxy whose forwarding headers the app believes |

## Security headers

<!-- verify: src/todo_web/security.py -->
```python title="src/todo_web/security.py"
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    ...

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault(
            "Content-Security-Policy",
            (
                "default-src 'self'; script-src 'self'; style-src 'self'; "
                "img-src 'self' data:; font-src 'self'; connect-src 'self'; "
                "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
            ),
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        if self.production:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response
```

The CSP allows only the app's own scripts, styles, and fonts. There is no inline
script. HSTS is added only in production, where HTTPS is real.

## Rate limits

<!-- verify: src/todo_web/security.py -->
```python title="src/todo_web/security.py"
class RateLimiter:
    """A small in-process limiter. One container process, one limiter."""

    def __init__(self) -> None:
        self._hits: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window: float) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = [hit for hit in self._hits[key] if hit > now - window]
            if len(hits) >= limit:
                self._hits[key] = hits
                return False
            hits.append(now)
            self._hits[key] = hits
            return True
```

Login and signup allow five attempts per minute per client address.
Forgot-password allows three. The limiter is per process, which is why the production design
uses one app process.

## Trust the proxy, not the header

Uvicorn is started with `--proxy-headers` only when `TRUST_PROXY=true`. Caddy
overwrites `X-Forwarded-For`. If the app trusted any incoming header, an
attacker could rotate the header and bypass the limit.

## The test

<!-- verify: tests/test_security.py -->
```python title="tests/test_security.py"
async def test_security_headers(client) -> None:
    response = await client.get("/login")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["referrer-policy"] == "same-origin"
```

```console
$ uv run pytest tests/test_security.py tests/test_web_auth.py -q
.............                                                            [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Harden the browser edge"
```

Next, write the review that ties the controls to tests.

## CSP and the theme script

The theme script is a separate file because the CSP blocks inline script. That
is not a workaround; it is the point. The page can still switch themes without
allowing arbitrary inline code.

The same rule applies to the password reveal and the request-id copy. Each
behavior lives in a local file the policy allows.

## Check yourself

Remove `script-src 'self'` from the CSP in a test build. The theme script stops
working. Put it back. A policy that allows everything is not a policy; it is a
comment.

Then send a request with a forged `X-Forwarded-For` and `TRUST_PROXY=false`. The
rate limit should key on the real socket address, not the header.

The app adds `X-Request-ID` to every response. That header is useful in a bug report, and it does not expose a secret.

Next: [A security review](/learn-py-web/part-6/a-security-review/).
