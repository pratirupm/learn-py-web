# Architecture decision record: v2

## Status

Accepted for the v2 edition.

## Context

The v1 edition built two Flask projects: a single-user app and a separate
authenticated app. That made accounts feel like a different program, hid the
schema migration, and forced readers to copy the finished auth project. The v2
edition rebuilds the book around one app that grows in place.

## Decisions

### One app, one database, one migration history

The reference app lives in `reference/todo-web/`. It starts with the task table
and grows accounts, sessions, tokens, and production files in the same project.
Alembic owns every schema change.

### FastAPI with an async stack

The app uses FastAPI, Uvicorn, async SQLAlchemy, `aiosqlite`, async tests, and
`run_in_threadpool` for Argon2. The server-rendered MPA and the JSON API share
the same event loop and the same services.

### MPA plus API over one service layer

The web router renders htpy components. The API router serializes Pydantic
models. Both call `services/`; routers do not write SQL. Domain errors are
mapped at the edge.

### Explicit SQL with a small loader

`.sql` files keep the SQL visible. A small async loader turns named statements
into functions. PugSQL is not used because it is synchronous and would block the
event loop.

### Server-side sessions and CSRF for the web

The web uses opaque session tokens stored hashed in SQLite, `HttpOnly` cookies,
rotation on login, and a signed double-submit CSRF token.

### Hashed bearer tokens and scopes for the API

The API uses `Authorization: Bearer` tokens stored hashed, with
`todos:read`/`todos:write` scopes and revocation. CSRF applies to cookie auth,
not bearer auth.

### Podman, Compose, and Caddy for production

The app runs in a non-root Podman image. Compose runs the app and Caddy. Caddy
terminates TLS and adds the proxy headers the app trusts only when
`TRUST_PROXY=true`.

### CI/CD is taught, not forced on this repository

The book repository has two active workflows: the book deploy and the reference
app checks. The app image and app deploy workflows live in
`reference/todo-web/deploy/github/` as reader examples. The reader supplies
their own server and secrets.

### Verification against the reference app

`scripts/verify.ts` checks code quotes against the reference app. The app's test
suite covers services, web, API, migrations, security, performance, and
cross-interface behavior.

## Consequences

- The book has one app to maintain.
- Accounts are a migration, not a second project.
- The web and API cannot drift on business rules without failing a
  cross-interface test.
- The app's production files are tested locally with Podman and Caddy.
- Behavior snapshots in `reference/checkpoints/` prove that each tested rule
  fails on the previous state and passes on its own. Full app-source snapshots
  for every chapter remain a future improvement; code quotes are checked against
  the final reference app.
