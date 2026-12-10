---
title: HTTP, HTML, and SQL
description: The three protocols behind the todo app, in plain language.
---

A web app is three conversations. The browser and server speak HTTP. The server
sends HTML. The server and database speak SQL. You do not need to master any of
them before starting, but the words should feel familiar.

## HTTP

HTTP is a request and a response. A request has a method, a path, headers, and
sometimes a body. A response has a status, headers, and a body.

| Method | Meaning in this book |
|---|---|
| GET | read a page or ask for data |
| POST | change something |

| Status | Meaning |
|---|---|
| 200 | here is the page |
| 303 | the change worked; read a different page |
| 400 | the request does not make sense |
| 403 | the request is not allowed |
| 404 | there is nothing at this address |
| 422 | the form arrived, but a value is wrong |
| 429 | too many attempts |
| 500 | the server failed |

A cookie is a small value the server asks the browser to keep and send back.
The app uses one cookie for a session and one for a CSRF token. The cookie is
not the data; it is a reference to data the server keeps.

## HTML

HTML is a tree of elements. A page has a head and a body. A form posts fields
to a URL.

```html
<form action="/tasks" method="post">
  <label for="title">New task</label>
  <input id="title" name="title" required>
  <button type="submit">Add</button>
</form>
```

The `name` attribute is the field name the server receives. The `id` connects a
label to an input. A button submits the form. No JavaScript is required.

The book writes HTML as Python components with htpy. The browser still receives
plain HTML. When a component is printed, it looks like the block above.

## CSS

The app uses Bootstrap 5.3 plus one local theme file. Bootstrap supplies the
grid, buttons, cards, forms, and utility classes; the theme supplies the neutral
palette, Inter, and the light and dark tokens. Both files are served locally, so
there is no third-party origin at runtime and the Content Security Policy can
stay strict.

## SQL

SQL is how the server asks SQLite for rows.

```sql
CREATE TABLE todos (
    id         INTEGER PRIMARY KEY,
    title      TEXT NOT NULL,
    category   TEXT NOT NULL DEFAULT '',
    done       INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);

SELECT id, title, category, done, created_at
FROM todos
WHERE done = 0
ORDER BY id DESC;
```

`CREATE TABLE` defines columns. `SELECT` reads rows. `INSERT` adds one.
`UPDATE` changes one. `DELETE` removes one. A `WHERE` clause chooses rows. A
parameter such as `:title` is a value supplied separately; it is never pasted
into the SQL string.

A primary key identifies a row. A foreign key points at a row in another table.
A unique constraint refuses duplicates. An index makes a lookup faster. A
transaction groups changes so they all succeed or all fail.

The book puts SQL in `.sql` files and a small loader turns each named query
into an async function. SQLAlchemy supplies the connection and the transaction.

Next: [set up your workbench](/learn-py-web/start/setup/).
