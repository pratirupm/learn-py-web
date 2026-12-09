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

:::note
The auth app uses the CSRF and rate-limit module that Part 7 explains. The tests
obtain a token through the harness in [auth test harness](/learn-py-web/appendix/auth-test-harness/);
copy its fixtures and helpers into `tests/conftest.py` before the first auth
test. If you are typing every file in order, copy `security.py` from the
reference app, or read the CSRF page now and return; the reference app keeps the
final wiring.
:::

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

## A second project

Part 6 starts a second project. The authenticated app adds `auth.py`,
`security.py`, `mailer.py`, `clock.py`, auth components, and auth SQL. The pages
show the changes; the complete source is in the book repository.

The simplest way to follow the part is to copy the complete auth project:

```console
$ git clone https://github.com/pratirupm/learn-py-web /tmp/learn-py-web
$ cp -r /tmp/learn-py-web/reference/todo-web-auth todo-web-auth
$ cd todo-web-auth
$ uv sync --locked
```

The copied project already has the auth schema, modules, tests, and
`pyproject.toml` name. It is the same app the pages explain.

If you are building every file from the single-user app instead, start with:

```console
$ cd ..
$ cp -r todo-web todo-web-auth
$ cd todo-web-auth
$ mv tests tests-single
$ mkdir tests
$ touch tests/__init__.py
$ uv add argon2-cffi "pydantic[email]" itsdangerous
```

Then replace the single-user modules with the auth versions shown in this part
and add the auth tests from the harness appendix. Move `tests-single` aside so
the old router tests do not run against the new routes. Edit `pyproject.toml`:
`name = "todo-web-auth"` and the script becomes `todo-web-auth = "todo_web.__main__:main"`.
The package name stays `todo_web`, so the imports in the pages still read the
same.

## The auth layout

The auth layout adds the current user and a CSRF token to the Part 3 shell. The
signup page calls:

```python title="src/todo_web/components/layout.py"
def csrf_input(token: str) -> BaseElement:
    return input(type="hidden", name="csrf_token", value=token)


def page(
    title: str,
    content: Node,
    *,
    user: User | None = None,
    token: str = "",
) -> Element:
    ...
```

The full layout adds the account navigation, the skip link, and the `lang`
attribute. The reference file is the complete version.

The auth app factory wires the services together:

```python title="src/todo_web/__init__.py"
from argon2 import PasswordHasher
from flask import Flask

from . import errors, log, security
from .auth import AuthService
from .clock import Clock, SystemClock
from .config import Settings
from .db import Database
from .mailer import ConsoleMailer, Mailer
from .web import bp


def create_app(settings: Settings | None = None, *, mailer: Mailer | None = None,
               hasher: PasswordHasher | None = None, clock: Clock | None = None) -> Flask:
    current_settings = settings or Settings()
    log.configure(current_settings)
    current_clock = clock or SystemClock()
    current_hasher = hasher or PasswordHasher()

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024

    database = Database(current_settings.database_path)
    auth = AuthService(database, current_settings, current_hasher, current_clock)
    app.extensions["db"] = database
    app.extensions["auth"] = auth
    app.extensions["limiter"] = security.RateLimiter(current_clock)
    app.extensions["csrf"] = security.CSRF(
        current_settings.secret_key.get_secret_value(),
        current_settings.csrf_max_age,
    )
    app.extensions["mailer"] = mailer or ConsoleMailer(
        enabled=current_settings.app_env != "production"
    )
    app.extensions["settings"] = current_settings

    app.register_blueprint(bp)
    security.register(app)
    errors.register(app)
    return app
```

The auth schema is not the single-user schema. Delete any old auth file and use
a fresh one:

```console
$ rm -f todos-auth.db
```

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
from pydantic import BaseModel, ConfigDict, EmailStr, Field

...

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

## The signup form

Email addresses are normalized before validation. A small helper keeps the
rule in one place:

```python title="src/todo_web/forms.py"
def _normalize_email(value: str) -> str:
    return value.strip().lower()
```

The signup form has an email and a password. `EmailStr` validates the address;
`SecretStr` masks the password in a `repr`:

```python title="src/todo_web/forms.py"
from pydantic import BaseModel, ConfigDict, EmailStr, SecretStr, field_validator

from .domain import check_password


class SignupForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    email: EmailStr
    password: SecretStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return _normalize_email(value)

    @field_validator("password")
    @classmethod
    def password_must_be_strong(cls, value: SecretStr) -> SecretStr:
        check_password(value.get_secret_value())
        return value
```

## The signup route

The route parses the form, creates the user, and redirects to login. It uses the
CSRF and rate-limit hooks from the security module; those are added in Part 7.

```python title="src/todo_web/web.py"
@bp.post("/signup")
def signup_post() -> ResponseReturnValue:
    ...
    try:
        form = SignupForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                signup_page(
                    csrf_token(),
                    errors=form_errors(exc),
                    email=request.form.get("email", ""),
                )
            ),
            422,
        )

    try:
        get_auth().create_user(form.email, form.password.get_secret_value())
    except IntegrityError:
        return redirect(url_for("web.login"), code=303)

    return redirect(url_for("web.login"), code=303)
```

## The auth service

The route delegates to a service. The service owns the database, the settings,
the hasher, the clock, and a dummy hash:

```python title="src/todo_web/auth.py"
class AuthService:
    def __init__(self, database, settings, hasher, clock) -> None:
        self.db = database
        self.settings = settings
        self.hasher = hasher
        self.clock = clock
        self.dummy_hash = hasher.hash("dummy-password-for-timing")


    def create_user(self, email: str, password: str) -> User:
        now = self.clock.now()
        password_hash = self.hash_password(password)
        user_id = self.db.queries.create_user(
            email=email,
            password_hash=password_hash,
            created_at=now,
        )
        row = self.db.queries.user_by_id(user_id=user_id)
        assert row is not None
        return User.model_validate(row)
```

## The signup page

<figure class="book-shot">
<a href="/learn-py-web/images/auth-signup.png"><img src="/learn-py-web/images/auth-signup.png" alt="The signup page" loading="lazy"></a>
<figcaption>The signup page uses the same Pico styles as the rest of the app.</figcaption>
</figure>

The route renders a component. The component takes the CSRF token, the field
errors, and the email draft:

```python title="src/todo_web/components/auth.py"
from htpy import Element, article, button, form, h1, input, label, p

from .layout import csrf_input, page


def signup_page(token: str, errors: dict[str, str] | None = None, email: str = "") -> Element:
    current_errors = errors or {}
    return page(
        "Sign up",
        article[
            h1["Sign up"],
            form(action="/signup", method="post")[
                csrf_input(token),
                label(for_="email")["Email"],
                input(type="email", id="email", name="email", value=email, required=True),
                current_errors.get("email") and p(role="alert")[current_errors["email"]] or None,
                label(for_="password")["Password"],
                input(type="password", id="password", name="password", required=True),
                button(type="submit")["Create account"],
            ],
        ],
        token=token,
    )
```

The real component adds `autocomplete`, a password error, and a login link.

## The user queries

```sql title="src/todo_web/sql/queries/users.sql"
-- :name create_user :insert
INSERT INTO users (email, password_hash, created_at)
VALUES (:email, :password_hash, :created_at);

-- :name user_by_email :one
SELECT id, email, password_hash, created_at
FROM users
WHERE email = :email;

-- :name user_by_id :one
SELECT id, email, password_hash, created_at
FROM users
WHERE id = :user_id;
```

Every value is bound. The email is normalized before it reaches this function,
and the hash is already a PHC string.

## The behavior

A signup form creates a user with a normalized email and a hashed password. A
second signup with the same email redirects to the login page without creating
another user, so the response does not reveal whether the account existed.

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

Once the auth code is in place, start with a fresh database:

```console
$ DATABASE_PATH=todos-auth.db uv run python -m todo_web
```

## If something went wrong

**`FOREIGN KEY constraint failed`**: `PRAGMA foreign_keys=ON` is missing, or the
`user_id` points at a user that was not inserted yet.

**`UNIQUE constraint failed: users.email`**: the email exists. Return the
generic message; do not say which field failed.

**`no such table: users`**: the database came from the single-user app. Use a
fresh `todos-auth.db`.

**`ValidationError: value is not a valid email address`**: the form reached
Pydantic with a malformed address. Re-render the form with `422`.

## Going deeper

<details>
<summary>Migrating single-user rows</summary>

A production migration would add a nullable `user_id`, create a legacy account,
assign every existing row to it, then make the column `NOT NULL`. The order
matters: add the column, backfill, then enforce. Never drop the old table in the
same migration that introduces the new one.

</details>

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web tests
$ git commit -m "Add users and signup"
```

Next, the password rules and the hashing itself.

Next: [passwords and signup](/learn-py-web/part-6/passwords-and-signup/).
