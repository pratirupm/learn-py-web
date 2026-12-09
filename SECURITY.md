# Security

This is the threat model for the reference authenticated app, the controls it
ships, and the risks it leaves open. It is a teaching document, not a
certification.

## Assets

- Passwords and password hashes
- Session tokens and cookies
- Password-reset tokens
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
| Forms | CSRF | signed double-submit bound to session | missing/forged/empty `403` |
| Login | guessing | rate limit, generic errors, dummy hash | five failures then `429` |
| Signup | enumeration | generic response, rate limit | duplicate response test |
| Reset | takeover | hashed token, expiry, single use, session deletion | reuse and expiry tests |
| Browser | XSS | htpy escaping, CSP, frame-ancestors | escaped title and headers |
| Browser | clickjacking | `frame-ancestors 'none'`, `X-Frame-Options` | header test |
| Database | injection | PugSQL bound parameters | quote-in-title test |
| Requests | oversized bodies | `MAX_CONTENT_LENGTH`, 413 | oversized body test |
| Logs | secret leakage | redaction, no bodies | logging review |
| Dependencies | known advisories | `uv audit`, locked versions | audit run |

## Controls

- Argon2id with the library defaults; a dummy hash for unknown emails.
- Password policy: 12–200 characters, no stripping.
- Session tokens: 32 random bytes, URL-safe, SHA-256 at rest.
- Session expiry: 30 days; expired rows are deleted on lookup.
- Login rotates the session; logout deletes the current session, and reset deletes all sessions.
- Reset tokens: 32 random bytes, hashed, 60-minute expiry, single use.
- CSRF: `itsdangerous` signed token in a cookie and a form field, bound to the
  session hash or `anon`, constant-time compare, 2-hour max age.
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production; `__Host-` names
  when secure.
- Rate limits: login 5/15 min per address and email, plus 20/15 min per address
  to cap unique-email attempts; signup and forgot 5/hour; reset 10/hour.
  `Retry-After` on 429.
- Authorization: every todo query includes the session user id; foreign and
  missing rows both return 404.
- Headers: CSP (`script-src 'self'; style-src 'self'; font-src 'self'`),
  `nosniff`, `Referrer-Policy`, `X-Frame-Options`, HSTS on HTTPS.
- Error messages are generic; 500s carry a request id and a log line.
- Dependencies are pinned in `uv.lock`; `uv audit` is part of the checks.

## Residual risks

- Signup returns the same `303 /login` for a new and a duplicate email, so the
  status is uniform. Forgot-password timing can still differ because the
  development mailer is synchronous; email verification remains out of scope.
- Rate limits are per process and in memory. A multi-process deployment needs a
  shared store. Behind a proxy, set `TRUST_PROXY=true` only when the proxy
  overwrites `X-Forwarded-For`; otherwise every client shares one rate-limit
  key.
- CSRF uses `SECRET_KEY`; rotating it invalidates outstanding tokens.
- Reset tokens appear in URLs and may be recorded by an access log or proxy.
  Redact the path in production.
- HSTS assumes TLS terminates at a proxy and `BASE_URL` is HTTPS.
- The app does not defend against a compromised host, a malicious extension,
  phishing, or a stolen device with a valid session.
- No email verification, 2FA, OAuth, roles, account deletion, or professional
  audit.

## Out of scope

Email delivery and verification, 2FA/OAuth/SSO, roles and administration,
account deletion, real TLS termination, backups, migrations, multi-process rate
limiting, DDoS, credential stuffing at scale, and a professional security audit.

## Review checklist

- [ ] Every mutation is a POST with a CSRF token.
- [ ] Every todo query includes the current user id.
- [ ] Missing and foreign rows both return 404.
- [ ] Passwords use Argon2id; no plaintext or fast hash.
- [ ] Session and reset tokens are random and stored hashed.
- [ ] Cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` in production.
- [ ] Login rotates the session; logout and reset delete sessions.
- [ ] Login, signup, forgot, and reset are rate limited.
- [ ] All SQL values are bound.
- [ ] Components escape user text.
- [ ] CSP, nosniff, frame-ancestors, and Referrer-Policy are present.
- [ ] Reset links expire, are single-use, and are not logged in production.
- [ ] `uv audit` is clean or the remaining advisory is understood.
