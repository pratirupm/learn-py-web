# Python and web style

The book teaches readable Python and a small, explicit web stack. These are
house conventions, not language rules.

## File order

1. Module docstring
2. `from __future__ import annotations`
3. Imports: standard library, third party, local
4. Constants
5. Models and types
6. Pure functions
7. Classes
8. Routes and entry points

Keep functions small, roughly 25 lines or fewer. Keep nesting to three levels.
Return early instead of nesting an `else`.

## Imports

- Group standard library, third party, then local, with a blank line between.
- Import the names you use; avoid `from module import *`.
- Use absolute imports from `todo_web` in application code.
- Let `uv run ruff check --fix` sort the block.

## Types

- Annotate public functions and route handlers.
- Use modern built-ins: `list[str]`, `dict[str, int]`, `str | None`.
- Use a `Protocol` for the PugSQL query surface and cast the module once.
- Do not use `Any` when a real type is available. `Any` is acceptable at a
  third-party boundary, not inside the app.

## Pydantic

- Models that cross a boundary are Pydantic models: forms, rows, settings.
- Read models use `ConfigDict(frozen=True, extra="ignore")`.
- Forms use `ConfigDict(extra="ignore")`.
- Use `SecretStr` for passwords and secrets; call `get_secret_value()` only at
  the hashing or verification call.
- Use `Field(repr=False)` for password hashes and token hashes.
- Validators call a pure function from `domain.py`; they do not contain the
  rule twice.
- CSRF is checked before Pydantic. A missing token is `403`, not `422`.
- `form_errors()` turns `ValidationError` into field messages; strip Pydantic's
  `"Value error, "` prefix.
- Never log a model that contains a secret.

## htpy

- Every page function returns `Element`.
- Pass text as a string; htpy escapes it. Do not pass `Markup` for user data.
- Use `class_` and `for_` for Python keywords; other underscores become hyphens.
- Keep components small and pure. A component receives data; it does not query
  the database.
- A form is a plain HTML form with `method="post"`. Primary actions do not
  depend on JavaScript; enhancement scripts are separate and optional.
- Every POST form includes `csrf_input(token)`.

## Flask

- Use an app factory: `create_app(settings=None, ...)`.
- Attach services to `app.extensions`; read them through typed helpers.
- Routes return `ResponseReturnValue`; errors raise `AppError`.
- Every mutation is `POST`, then `303 See Other`, then `GET`.
- Validation failures re-render with `422` and keep the draft.
- Missing rows and foreign rows both return `404`.
- Use `url_for` in redirects and links.

## SQL

- SQL lives in `sql/queries/*.sql`; schema lives in `sql/schema.sql`.
- Bind every value. Never format user input into SQL.
- Name queries clearly; use `:one`, `:many`, `:insert`, `:affected`, `:scalar`.
- A write that changes several rows uses `with queries.transaction():`.
- Keep transactions short. SQLite allows one writer at a time.
- Every todo query includes `user_id` in the authenticated app.

## Security

- Argon2id for passwords; no fast hash.
- Session and reset tokens come from `secrets`; store only a SHA-256 hash.
- Cookies: `HttpOnly`, `SameSite=Lax`, `Secure` in production, `Path=/`.
- CSRF: signed double-submit, bound to the session hash, checked first.
- Security headers on every response; HSTS only for HTTPS.
- Never log passwords, tokens, email addresses, or form bodies.
- Generic messages for login, signup, and reset.

## Tests

- One behavior per test; the name is a sentence.
- Unit tests for rules and models; router tests for Flask; end-to-end tests for
  sockets, restarts, and concurrency.
- Use a temporary database and a fresh app per test.
- Use the fake clock for expiry and rate limits; do not sleep.
- Use fast Argon2 parameters in tests.
- Run `uv run pytest --cov --cov-fail-under=90` before a commit.

## Checks

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```

Then read the changed file once as a person who has never seen Python. If a
line needs a second pass, simplify it.
