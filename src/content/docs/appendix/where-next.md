---
title: Where next
description: Postgres, background jobs, observability, and the next project.
---

The app is a complete small system. The next step depends on what you want to
learn.

## Postgres

SQLite is excellent for one process and a small team. Postgres is the next step
when several processes write at once, when you need richer types, or when a
hosted database is part of the deployment. The [PostgreSQL
appendix](/learn-py-web/appendix/postgresql/) shows the driver, URL, and SQL
changes. The service layer stays the same.

## Background work

Password reset uses a console mailer. A production mailer should not block the
request. The [background jobs appendix](/learn-py-web/appendix/background-jobs/)
shows an outbox table and a worker. The concurrency chapter's `queue.Queue` is
the in-process version; a real deployment uses a durable queue or a hosted
service.

## Async

The core app is async end to end: FastAPI, async SQLAlchemy, `aiosqlite`, and
async tests. The [advanced async
appendix](/learn-py-web/appendix/advanced-async/) covers `TaskGroup`, timeouts,
cancellation, and `to_thread` for CPU-bound work.

## HTMX and interactivity

The app uses plain forms. HTMX adds partial updates without a full page reload.
htpy can render the partial, and the server can return that fragment. Start
with one behavior, keep the no-JavaScript fallback, and test both paths. The
[HTMX appendix](/learn-py-web/appendix/htmx/) has a small example.

## Observability

The app logs one JSON line per request with a request id. The next step is
metrics and traces: request latency, error rate, database time, and a trace id
that crosses the proxy and the app. OpenTelemetry is a common standard; choose
one backend after you know which questions you need to answer.

## Kubernetes and Terraform

Podman Compose is enough for one small host. Kubernetes adds scheduling,
self-healing, and a larger operational surface. Terraform describes
infrastructure as code. Both are worth learning after the single-host deploy is
boring, not before.

## Testing and security

Add property-based tests for title and email edge cases. Add mutation testing to
see whether the suite notices a changed condition. Read the OWASP Top Ten and
map each item to a control in this app. The security review page is a starting
point, not a certificate.

## Read the code

The reference app is the source of truth:

```console
$ git clone https://github.com/pratirupm/learn-py-web
```

- `reference/todo-web/` — the one app: MPA, API, migrations, and deploy files.

Your own project is `todo-web/` in the folder you made. Run its tests, change one
behavior, and watch a test fail. That is the same loop the book used, now with
your own question.

Next: [the start of the book](/learn-py-web/start/who-this-is-for/).
