---
title: Glossary
description: The words the book uses, in plain language.
---

**Alembic** — the migration tool that applies versioned schema changes.

**API** — an interface for programs. This app exposes JSON under `/api/v1`.

**Argon2id** — a memory-hard password hash. The app stores its PHC string.

**ASGI** — the async interface between Python web apps and servers.

**async** — code that can pause at an `await` and let another task run.

**authorization** — deciding what a signed-in user may touch.

**bearer token** — a token sent in an `Authorization: Bearer` header.

**Bootstrap** — the local CSS framework that supplies the app’s layout,
buttons, cards, and forms.

**cache** — a stored response or file reused to avoid work.

**CSRF** — cross-site request forgery. Another site makes a browser send a
request the user did not intend.

**cookie** — a small value a server asks the browser to keep and send back.

**dependency** — a package the project uses.

**end-to-end test** — a test that uses the whole app over a socket.

**escaping** — turning characters such as `<` into entities so text cannot
become markup.

**FastAPI** — the async web framework used by the app.

**fixture** — setup code pytest runs for a test.

**foreign key** — a column that points at a row in another table.

**GIL** — the global interpreter lock in the default Python build.

**hash** — a one-way fingerprint of a value.

**HSTS** — a header that tells a browser to use HTTPS.

**htpy** — a library that builds HTML from Python elements.

**idempotent** — repeating an action gives the same end state.

**IDOR** — insecure direct object reference. An id reaches a row the user should
not see.

**index** — a lookup structure that avoids a full table scan.

**lock** — a way to let one thread enter a critical section at a time.

**migration** — a versioned change to a database schema.

**N+1** — one query for a list plus one query per row.

**opaque token** — a random value with no meaning beyond its lookup.

**ORM** — a library that maps objects to database rows. This app does not use
one.

**PHC string** — the text format that records a password hash and its settings.

**query loader** — the small module that turns named SQL files into async functions.

**Pydantic** — a validation library for data models and settings.

**query plan** — the database's description of how it will run a query.

**scope** — a permission attached to an API token.

**rate limit** — a cap on attempts in a time window.

**redirect** — a response that tells the browser to read another URL.

**schema** — the tables, columns, and constraints a database allows.

**service** — code that holds a business rule and does not know about HTTP.

**session** — a server-side record of a signed-in person.

**SQLAlchemy** — a database toolkit that manages connections and transactions.

**SQLite** — a file-based relational database.

**thread** — a path of execution inside one process.

**transaction** — a group of changes that succeed or fail together.

**uv** — the package manager and Python runner used by the book.

**WAL** — SQLite's write-ahead log, which lets readers work while a writer
writes.

**WSGI** — the older synchronous interface between Python web apps and
servers. This app uses ASGI.

**XSS** — cross-site scripting. User text becomes executable markup.

Next: [testing and debugging](/learn-py-web/appendix/testing-and-debugging/).
