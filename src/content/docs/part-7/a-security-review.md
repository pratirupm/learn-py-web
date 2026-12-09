---
title: A security review
description: Map threats to controls, run the suite, audit dependencies, and write down what is out of scope.
---

Security is not a feature you finish. This is a review step: it adds no new
behavior. It turns the previous pages into a set of claims, each backed by a
control and a test. This page turns the previous pages into a review you can run
before calling the app done.

It does not make the app audited. It makes the assumptions visible.

## New words

| Word | Meaning |
| --- | --- |
| threat model | the assets, attackers, and paths you defend against |
| attack surface | every input and route an attacker can reach |
| defense in depth | more than one control for the same risk |
| least privilege | giving a query or user the minimum access it needs |
| dependency audit | checking libraries for known vulnerabilities |
| PII | personally identifiable information, such as an email address |

## The threat model

| Asset | Threat | Control | Test |
|---|---|---|---|
| Passwords | database leak | Argon2id, no plaintext | hash prefix and salt tests |
| Sessions | cookie theft | hashed tokens, rotation, `HttpOnly` | cookie and rotation tests |
| Tasks | IDOR | `user_id` in every query | two-user tests |
| Forms | CSRF | signed double-submit bound to session | missing, forged, empty `403` |
| Login | guessing | rate limit, generic errors, dummy hash | five failures then `429` |
| Signup | enumeration | generic response, rate limit | duplicate response test |
| Reset | takeover | single-use hashed token, expiry, session deletion | reuse and expiry tests |
| Browser | XSS, clickjacking | htpy escaping, CSP, frame-ancestors | escaped title and headers |
| Database | injection | PugSQL bound parameters | quote-in-title test |
| Logs | secret leakage | redaction, no request bodies | logging review |
| Dependencies | known CVEs | `uv audit`, locked versions | audit run |

## The test matrix

Run the whole suite, then read the names. Every row should have a test or a
named manual review whose failure would be obvious:

```console
$ uv run pytest --cov --cov-fail-under=90
68 passed
Required test coverage of 90% reached. Total coverage: 93.05%
```

The exact counts grow as you add cases. The point is that security tests live
beside behavior tests, not in a document someone forgets.

## Dependencies

```console
$ uv lock --check
$ uv audit
```

`uv lock --check` confirms the lockfile matches `pyproject.toml`. `uv audit`
checks the locked versions against known advisories. Run both when you update a
dependency, not only at release. Pin versions in the lockfile and read the
changelog before a major upgrade. A dependency is code you ship.

## Secrets and logs

- Read secrets from the environment, never from a committed file.
- `SECRET_KEY` is a secret; `BASE_URL` and `SECURE_COOKIES` are configuration.
- Never log passwords, session tokens, reset tokens, or form bodies.
- Log user ids, routes, status codes, and request ids.
- Treat email addresses as PII; do not put them in public dashboards.
- Reset links can appear in access logs; redact the path at the proxy.

## What this app does not defend against

- A compromised host or database
- A malicious browser extension
- Phishing after login
- Email delivery, verification, and reset abuse at scale
- 2FA, OAuth, SSO, or account recovery without email
- DDoS and credential stuffing beyond a single-process rate limit
- A determined attacker with a valid session and the user's device

Write these down. “Out of scope” is a security decision, not an omission.

## The review checklist

- [ ] Every mutation is a `POST` with a CSRF token.
- [ ] Every todo query includes the current user id.
- [ ] A missing row and a foreign row both return `404`.
- [ ] Passwords use Argon2id; no plaintext or fast hash.
- [ ] Session and reset tokens are random and stored hashed.
- [ ] Cookies are `HttpOnly`, `SameSite=Lax`, and `Secure` in production.
- [ ] Login rotates the session; logout and reset delete sessions.
- [ ] Login and reset bodies are generic; unknown emails use a dummy hash.
- [ ] Login, signup, forgot, and reset are rate limited by client address.
- [ ] All SQL values are bound.
- [ ] Components escape user text.
- [ ] CSP, `nosniff`, `frame-ancestors`, and `Referrer-Policy` are present.
- [ ] Reset links expire, are single-use, and are not logged in production.
- [ ] `uv audit` is clean or the remaining advisory is understood.

## If something went wrong

**A test passes but the row is still reachable**: assert the body and the
database state, not only the status code.

**`uv audit` reports a transitive dependency**: update the parent, or document
why the advisory does not apply. Do not ignore it silently.

**A checklist item is “we will do it later”**: write the test now, even if it is
marked with a reason. A later without a test becomes a never.

## Write it down

Create `SECURITY.md` with the threat model, the checklist, and the out-of-scope
list. Keep it short; it is a map, not a novel:

```markdown title="SECURITY.md"
# Security

## Assets
Passwords, sessions, reset tokens, tasks, email addresses, and the signing key.

## Controls
Argon2id, hashed tokens, CSRF, rate limits, ownership in every query, headers.

## Out of scope
Email delivery, 2FA/OAuth, a compromised host, and a professional audit.
```

## Save this step

```console
$ git add tests/ SECURITY.md
$ git commit -m "Add the security review"
```

The app is complete: accounts, sessions, reset, ownership, and a review with
evidence. The appendices are the reference you will come back to.

Next: [uv, pytest, and PugSQL commands](/learn-py-web/appendix/commands/).
