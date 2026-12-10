---
title: A security review
description: Map assets to threats, controls, and tests, then write down what is out of scope.
---

Security is not a feature you finish. This is a review step. It turns the
previous pages into claims, each backed by a control and a test.

## New words

| Word | Meaning |
| --- | --- |
| threat model | the assets, attackers, and paths to defend |
| attack surface | every input and route an attacker can reach |
| defense in depth | more than one control for the same risk |
| out of scope | a risk this app deliberately does not solve |

## The threat model

| Asset | Threat | Control | Test |
|---|---|---|---|
| Passwords | database leak | Argon2id, no plaintext | hash prefix and salt tests |
| Sessions | cookie theft | hashed tokens, rotation, `HttpOnly` | cookie and rotation tests |
| Tasks | IDOR | `user_id` in every query | two-user tests |
| Forms | CSRF | signed double-submit | missing and forged token tests |
| Login | guessing | rate limit, generic errors | five failures then 429 |
| Signup | enumeration | generic response, rate limit | duplicate and rate-limit tests |
| Reset | takeover | single-use hashed token, expiry, session deletion | reuse and expiry tests |
| Browser | XSS, clickjacking | htpy escaping, CSP, frame-ancestors | escaped title and headers |
| Database | injection | bound parameters in SQL files | quote-in-title test |
| Logs | secret leakage | no bodies, no tokens | log field review |
| API | token abuse | hashed tokens, scopes, revocation | scope and revoke tests |

## What to run

```console
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```

The test count and coverage are evidence. The audit checks the dependency tree
for known vulnerabilities. Neither one proves the app is safe; together they
catch a class of mistakes.

## What is out of scope

- Email delivery. The app has a mailer seam and a fake in tests; a real provider
  is a deployment choice.
- Multi-process rate limiting. The design uses one app process.
- Malware scanning, WAF rules, and DDoS protection. Those belong to the host.
- A full audit. This review makes the assumptions visible; it does not certify
  the app.

## Write it down

The app repository has a `SECURITY.md` with the same table, the supported
versions, and a contact path for reports. A security review that lives only in
your head disappears on the next change.

## Save this step

```console
$ git add SECURITY.md
$ git commit -m "Document the security review"
```

Next, the JSON API exposes the same services.

Next: [JSON from the same services](/learn-py-web/part-7/json-from-the-same-services/).
