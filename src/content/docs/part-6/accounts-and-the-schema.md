---
title: Accounts and the schema
description: Add users, connect every todo to an owner, and create the first account.
---

The app works for one person. The next step changes everything: a task belongs
to an account. That means a new table, a new column, and a rule that every query
must respect.

We are not bolting a login box onto the old app. We are giving the data an
owner. Once `todos.user_id` exists, authorization becomes a property of the
query, not a check someone might forget.

## New words

| Word | Meaning |
|---|---|
| schema | the tables and columns a database is allowed to contain |
| migration | a versioned change to a schema |
| row | one record in a table |
| foreign key | a column that points at a row in another table |
| unique constraint | the database refuses a duplicate value |
| hash | a one-way fingerprint of data |
| authorization | deciding what a signed-in user may touch |

## A fresh database

The auth app has a different schema from the single-user app. Use a separate
file:

```console
$ DATABASE_PATH=todos-auth.db uv run python -m todo_web
```

The single-user file stays as it is. A production migration would assign old
rows to an account; the “Going deeper” section sketches it.

## The schema

Two tables make the app multi-user:

<!-- verify: auth:src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    INTEGER NOT NULL
);
```

<!-- verify: auth:src/todo_web/sql/schema.sql -->
```sql title="src/todo_web/sql/schema.sql"
CREATE TABLE IF NOT EXISTS todos (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      TEXT NOT NULL,
    done       INTEGER NOT NULL DEFAULT 0,
    created_at INTEGER NOT NULL
);
```

`REFERENCES users(id)` is a foreign key. SQLite enforces it when
`PRAGMA foreign_keys=ON` is set. `ON DELETE CASCADE` means deleting an account
also deletes its tasks, instead of leaving orphan rows.

## The user model

<!-- verify: auth:src/todo_web/models.py -->
```python title="src/todo_web/models.py"
class User(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    id: int
    email: EmailStr
    password_hash: str = Field(repr=False)
    created_at: int
```

`EmailStr` validates the address. `repr=False` keeps the hash out of a debug
print. The model is frozen, so a user value cannot change underneath a request.

## Normalize the email

Email addresses are case-insensitive in practice. Store lowercase and trimmed:

<!-- verify: auth:src/todo_web/forms.py -->
```python title="src/todo_web/forms.py"
@field_validator("email")
@classmethod
def normalize_email(cls, value: str) -> str:
    return _normalize_email(value)
```

The unique constraint is the real guard. Two requests can race between a
`SELECT` and an `INSERT`; the database is the only place that can settle it.
Catch the unique violation and return the same generic signup message.

## The user queries

```sql title="src/todo_web/sql/queries/users.sql"
-- :name create_user :insert
INSERT INTO users (email, password_hash, created_at)
VALUES (:email, :password_hash, :created_at);
```

Every value is bound. The email is normalized before it reaches this function,
and the hash is already a PHC string.

## The behavior

A signup form creates a user with a normalized email and a hashed password. A
second signup with the same email fails with a generic message.

```python title="tests/test_auth.py"
def test_signup_creates_a_hashed_user(client, db) -> None:
    response = signup(client)

    assert response.status_code == 303
    assert response.headers["Location"] == "/login"

    row = db.queries.user_by_email(email="ada@example.com")
    assert row is not None
    assert row["password_hash"].startswith("$argon2id$")
```

Signup does not create a session. It redirects to the login form. Session
creation arrives in two pages.

## If something went wrong

**`FOREIGN KEY constraint failed`**: `PRAGMA foreign_keys=ON` is missing, or the
`user_id` points at a user that was not inserted yet.

**`UNIQUE constraint failed: users.email`**: the email exists. Return the
generic message; do not say which field failed.

**`no such table: users`**: the database came from the single-user app. Use a
fresh `todos-auth.db`.

**`ValidationError: value is not a valid email address`**: the form reached
Pydantic with a malformed address. Re-render the form with `422`.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/models.py src/todo_web/forms.py src/todo_web/sql tests
$ git commit -m "Add users and signup"
```

Next, the password rules and the hashing itself.

Next: [passwords and signup](/learn-py-web/part-6/passwords-and-signup/).
