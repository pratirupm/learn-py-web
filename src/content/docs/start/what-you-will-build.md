---
title: What you will build
description: A server-rendered todo app with forms, filters, SQLite, accounts, and tests.
---

The app is a private todo list that runs in the browser and keeps its data in
SQLite. You sign up, log in, and add a task with a form. The server validates
it, stores it, and redirects back to your list. You can tick a task done, edit
its title, filter the list, and delete it. Another account cannot see or change
your tasks.

Parts 2–5 build the single-user version. Parts 6–7 add accounts, sessions,
password reset, CSRF, per-user authorization, and security headers, with tests
for each one.

Every primary action is a form submission or a link, every successful change
ends in a redirect, and every page is rendered on the server. That makes the
browser simple and the server honest: the state lives in one place. A small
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

## The routes

| Method | Path | What happens |
|---|---|---|
| GET | `/signup` | Show the signup form |
| POST | `/signup` | Create an account |
| GET | `/login` | Show the login form |
| POST | `/login` | Sign in |
| POST | `/logout` | Delete the session and return to login |
| GET/POST | `/forgot-password` | Request a reset link (printed in development) |
| GET/POST | `/reset-password/{token}` | Set a new password with a single-use link |
| GET | `/` | Your tasks; `?filter=all\|active\|done` narrows the list |
| POST | `/todos` | Validate and create; redirect on success, `422` on bad input |
| POST | `/todos/{id}/toggle` | Flip done; redirect, or `404` if the id is missing |
| GET | `/todos/{id}/delete` | Show the delete confirmation, or `404` |
| POST | `/todos/{id}/delete` | Delete after confirmation; redirect, or `404` |
| GET | `/todos/{id}/edit` | Show the edit form, or `404` |
| POST | `/todos/{id}` | Update the title; redirect, `422`, or `404` |
| GET | `/health` | Answer `ok` so a test can prove the server is alive |

## The stack

| Concern | Choice |
|---|---|
| Language | Python 3.14 |
| Package manager | uv |
| HTTP | Flask 3.x |
| HTML | htpy 26.5.1 — components in Python |
| Models and forms | Pydantic 2.14 |
| Database | SQLite through SQLAlchemy 2.0 and PugSQL 0.3 |
| Styling | Bootstrap 5.3, a local zinc theme, and Inter |
| Passwords | Argon2id |
| Sessions | opaque tokens stored hashed in SQLite |
| Security | CSRF, CSP, rate limits, security headers |
| Tests | unit, model, router, HTTP end-to-end, and security tests |

Every dependency is introduced when the step first needs it. Some pages add a
package before the first test so the failure is a missing API, not a missing
package; the test still comes before the implementation.

## What “finished” means

The single-user app has tests that restart the server and send twenty writes at
once. The authenticated app adds tests that prove one user cannot touch another
user's tasks, reuse a reset link, or post a form without a CSRF token. The last
page runs those tests and the quality checks in front of you.

Next: [how this book works](/learn-py-web/start/how-this-book-works/).
