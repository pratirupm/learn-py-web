---
title: What you will build
description: One FastAPI app with a server-rendered MPA, a JSON API, accounts, and a production stack.
---

The app is a private todo list. You sign up, log in, and add a task with a form.
The server validates it, stores it, and redirects back to your list. You can
tick a task done, edit its title, filter the list, and delete it. Another account
cannot see or change your tasks.

The same app also has a JSON API. A script with a bearer token can list, create,
update, and delete the same tasks. Both the web page and the API call the same
service functions. There is no second app and no copied project.

Parts 1–7 build the app. Part 8 runs it in a Podman container behind Caddy, with
database migrations, structured logs, GitHub Actions, image publishing, an SSH
deploy, and backups.

Every primary action is a form submission or a link, every successful change
ends in a redirect, and every page is rendered on the server. A small
progressive script adds a theme switch, password reveal, and request-id copy;
the app still works with JavaScript disabled.

<figure class="book-shot">
<a href="/learn-py-web/images/todo-desktop.png"><img src="/learn-py-web/images/todo-desktop.png" alt="The finished todo app on a desktop browser" loading="lazy"></a>
<figcaption>The finished list, filters, and create form.</figcaption>
</figure>

On a narrow screen the same page reflows without horizontal scrolling.

<figure class="book-shot book-shot--phone">
<a href="/learn-py-web/images/todo-mobile.png"><img src="/learn-py-web/images/todo-mobile.png" alt="The finished todo app at a phone width" loading="lazy"></a>
<figcaption>The same page at 390 pixels wide.</figcaption>
</figure>

## The MPA routes

| Method | Path | What happens |
|---|---|---|
| GET | `/signup` | Show the signup form |
| POST | `/signup` | Create an account |
| GET | `/login` | Show the login form |
| POST | `/login` | Sign in |
| POST | `/logout` | Delete the session and return to login |
| GET/POST | `/forgot-password` | Request a reset link (printed in development) |
| GET/POST | `/reset-password/{token}` | Set a new password with a single-use link |
| GET | `/tasks` | Your tasks; `?filter=all\|active\|done` narrows the list |
| POST | `/tasks` | Validate and create; redirect on success, `422` on bad input |
| POST | `/tasks/{id}/toggle` | Flip done; redirect, or `404` if the id is missing |
| GET | `/tasks/{id}/delete` | Show the delete confirmation, or `404` |
| POST | `/tasks/{id}/delete` | Delete after confirmation; redirect, or `404` |
| GET | `/tasks/{id}/edit` | Show the edit form, or `404` |
| POST | `/tasks/{id}` | Update the title; redirect, `422`, or `404` |
| GET | `/tokens` | Create, list, and revoke API tokens |
| GET | `/health` | Answer `ok` so a container or proxy can poll it |

## The API routes

| Method | Path | What happens |
|---|---|---|
| GET | `/api/v1/tasks` | List your tasks as JSON |
| GET | `/api/v1/tasks/{id}` | Read one task |
| POST | `/api/v1/tasks` | Create a task |
| PATCH | `/api/v1/tasks/{id}` | Update a task |
| DELETE | `/api/v1/tasks/{id}` | Delete a task |
| GET | `/api/docs` | OpenAPI documentation |

## The stack

| Concern | Choice |
|---|---|
| Language | Python 3.14 |
| Package manager | uv |
| HTTP | FastAPI on Uvicorn |
| HTML | htpy 26.5 — components in Python |
| Models and forms | Pydantic 2.14 |
| Database | SQLite through async SQLAlchemy 2.0 and `aiosqlite` |
| SQL | `.sql` files and a small async query loader |
| Migrations | Alembic from the first table |
| Styling | Bootstrap 5.3, a local zinc theme, and Inter |
| Passwords | Argon2id, run in a threadpool |
| Sessions | opaque tokens stored hashed in SQLite |
| API auth | hashed bearer tokens with scopes |
| Security | CSRF, CSP, rate limits, security headers |
| Production | Podman, Compose, Caddy, GitHub Actions, GHCR |
| Tests | service, web, API, migration, security, and cross-interface |

Every dependency is introduced when the step first needs it. Some pages add a
package before the first test so the failure is a missing API, not a missing
package; the test still comes before the implementation.

## What “finished” means

The app has tests that prove one user cannot touch another user's tasks, reuse a
reset link, post a form without a CSRF token, or use a read-only token to write.
The API and the web page have a cross-interface test. The last part builds the
image, deploys it, and restores a backup.

Next: [how this book works](/learn-py-web/start/how-this-book-works/).
