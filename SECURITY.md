# Security

This is the threat model for the reference app, the controls it ships, and the
risks it leaves open. It is a teaching document, not a certification.

## Assets

- Passwords and password hashes
- Session tokens and cookies
- Password-reset tokens
- API bearer tokens
- A user's tasks
- Email addresses
- The signing key

## Threat model

| Asset | Threat | Control | Test |
|---|---|---|---|
| Passwords | database leak | Argon2id, unique salts, no plaintext | hash prefix and salt tests |
| Sessions | cookie theft | opaque tokens, hashed at rest, rotation | cookie and rotation tests |
| Sessions | fixation | new token on login | rotation test |
| Tasks | IDOR | `user_id` in every query | two-user tests |
| Web forms | CSRF | signed double-submit cookie and field | missing and forged token tests |
| API | token abuse | hashed bearer tokens, scopes, revocation | scope and revoke tests |
| Login | guessing | rate limit, generic errors, dummy hash | five failures then 429 |
| Signup | enumeration | generic response, unique constraint | duplicate response test |
| Reset | takeover | hashed token, expiry, single use, session deletion | reuse and expiry tests |
| Browser | XSS | htpy escaping, CSP, frame-ancestors | escaped title and headers |
| Browser | clickjacking | `frame-ancestors 'none'`, `X-Frame-Options` | header test |
| Database | injection | bound parameters in `.sql` files | quote-in-title test |
| Logs | secret leakage | request fields only, no bodies or tokens | log review |
| Dependencies | known advisories | `uv audit`, locked versions | audit run |

## Controls

- Argon2id with configurable cost; tests use low cost, production uses defaults.
- Password policy: at least 12 characters, no stripping.
- Session tokens: 32 random bytes, URL-safe, SHA-256 at rest, 14-day expiry.
- Login rotates the session; logout deletes it; reset deletes every session.
- Reset tokens: random, hashed, 60-minute expiry, single use.
- CSRF: `itsdangerous` signed token in a cookie and a form field, constant-time
  compare, 8-hour max age.
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production.
- API tokens: random `todo_` values, SHA-256 at rest, scopes
  (`todos:read`, `todos:write`), expiry, revocation.
- Authorization: every task query includes the owner id; missing and foreign
  rows both return 404.
- Rate limits: login and signup 5/minute per address, forgot 3/minute per
  address.
- Headers: CSP with `script-src 'self'`, `nosniff`, `Referrer-Policy`,
  `X-Frame-Options`, HSTS in production.
- Error messages are generic; 500s carry a request id and a log line.
- Dependencies are pinned in `uv.lock`; `uv audit` is part of the checks.

## Residual risks

- Rate limits are in memory and per process. The deployment uses one app
  container. A multi-process deployment needs a shared store.
- Behind a proxy, set `TRUST_PROXY=true` only when the proxy overwrites
  `X-Forwarded-For`. Otherwise every client shares one rate-limit key.
- CSRF uses `SECRET_KEY`; rotating it invalidates outstanding tokens.
- Reset tokens appear in URLs. The app redacts `/reset-password/<token>` in its
  request log, and the Caddyfile redacts the same path in access logs. Any other
  proxy in front of the app must do the same.
- HSTS assumes TLS terminates at Caddy and `BASE_URL` is HTTPS.
- The app does not defend against a compromised host, a malicious extension,
  phishing, or a stolen device with a valid session.
- No email verification, 2FA, OAuth, roles, account deletion, or professional
  audit.
- SQLite backups are the operator's job; the scripts are a starting point.
- The console mailer does not send email in production. Configure a provider
  before relying on password reset.

## Out of scope

Email delivery and verification, 2FA/OAuth/SSO, roles and administration,
account deletion, multi-process rate limiting, DDoS, credential stuffing at
scale, and a professional security audit.

## Review checklist

- [ ] Every web mutation is a POST with a CSRF token.
- [ ] Every task query includes the owner id.
- [ ] Missing and foreign rows both return 404.
- [ ] Passwords use Argon2id; no plaintext or fast hash.
- [ ] Session and reset tokens are random and stored hashed.
- [ ] API tokens are hashed, scoped, and revocable.
- [ ] Cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` in production.
- [ ] Login rotates the session; logout and reset delete sessions.
- [ ] Login, signup, and forgot-password are rate limited.
- [ ] All SQL values are bound.
- [ ] Components escape user text.
- [ ] CSP, nosniff, frame-ancestors, and Referrer-Policy are present.
- [ ] Reset links expire and are single-use.
- [ ] `uv audit` is clean or the remaining advisory is understood.
