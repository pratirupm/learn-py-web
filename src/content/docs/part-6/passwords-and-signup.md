---
title: Passwords and signup
description: Hash with Argon2id, enforce a password policy, and keep duplicate signup generic.
---

A password is a secret a person types. The database must never store it. We
store a hash instead: a one-way fingerprint that is deliberately slow to
compute. Argon2id is the current recommendation for new applications.

## New words

| Word | Meaning |
| --- | --- |
| hash | a one-way fingerprint of a value |
| salt | random bytes mixed into a hash so equal passwords differ |
| Argon2id | a memory-hard password-hashing function |
| PHC string | a text format that records the algorithm and its settings |
| dummy hash | a hash used to equalize the unknown-email path |
| generic message | a response that does not reveal whether an account exists |

## Add the dependency

The auth project already added these packages. If you are starting from a bare
project, run:

```console
$ uv add argon2-cffi 'pydantic[email]'
```

`argon2-cffi` provides `PasswordHasher`. The `email` extra installs
`email-validator`, which Pydantic uses for `EmailStr`.

## The policy

<!-- verify: auth:src/todo_web/domain.py -->
```python title="src/todo_web/domain.py"
MIN_PASSWORD_LEN = 12
MAX_PASSWORD_LEN = 200

...

def check_password(raw: str) -> str:
    ...
    if len(raw) < MIN_PASSWORD_LEN:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LEN} characters.")
    if len(raw) > MAX_PASSWORD_LEN:
        raise ValueError(f"Password is too long (max {MAX_PASSWORD_LEN} characters).")
    return raw
```

The validator checks the length without stripping spaces. A passphrase can
contain spaces; the app should not trim it.

<!-- verify: auth:src/todo_web/forms.py -->
```python title="src/todo_web/forms.py"
@field_validator("password")
@classmethod
def password_must_be_strong(cls, value: SecretStr) -> SecretStr:
    check_password(value.get_secret_value())
    return value
```

`SecretStr` masks the value in a `repr`. The raw value is available only through
`get_secret_value()`, which the hashing code calls at the last moment.

## Hash and verify

<!-- verify: auth:src/todo_web/auth.py -->
```python title="src/todo_web/auth.py"
class AuthService:
    ...

    def hash_password(self, password: str) -> str:
        return self.hasher.hash(password)

    def verify_password(self, password_hash: str, password: str) -> bool:
        try:
            return self.hasher.verify(password_hash, password)
        except VerifyMismatchError, VerificationError, InvalidHashError:
            return False
```

The hash starts with `$argon2id$` and records the parameters. Two hashes of the
same password differ because each one has a fresh salt.

## The dummy hash

If an email is unknown, the login route still verifies the supplied password
against a dummy hash. That keeps the unknown-email path close to the wrong-
password path in time. It is not a perfect timing defense, but it is better than
returning immediately.

```python title="src/todo_web/auth.py"
class AuthService:
    ...
    def authenticate(self, email: str, password: str) -> User | None:
        ...
        if user is None:
            self.verify_password(self.dummy_hash, password)
            return None
```

The response is the same generic `422` for both cases.

## The behavior

A weak password is rejected. A duplicate signup is generic. A stored hash uses
Argon2id and a unique salt.

```python title="tests/test_auth.py"
def test_weak_password_is_rejected(client, db) -> None:
    response = signup(client, password="short")

    assert response.status_code == 422
    assert "Password must be at least 12 characters." in response.text
    assert db.queries.user_by_email(email="ada@example.com") is None
```

```python title="tests/test_auth.py"
def test_argon2_prefix_and_unique_salts(client, db) -> None:
    signup(client, "ada@example.com")
    signup(client, "grace@example.com")

    ada = db.queries.user_by_email(email="ada@example.com")
    grace = db.queries.user_by_email(email="grace@example.com")
    assert ada["password_hash"].startswith("$argon2id$")
    assert grace["password_hash"].startswith("$argon2id$")
    assert ada["password_hash"] != grace["password_hash"]
```

## Duplicate signup

The unique constraint catches the race. The route catches `IntegrityError` and
redirects to the login page, exactly as a new account does. It does not say that
the email exists, because that would turn signup into an account-enumeration
tool.

## If something went wrong

**`VerificationError`**: the stored hash is malformed. Check that the database
column holds the full PHC string.

**The hash is too slow in tests**: inject a `PasswordHasher` with lower cost
parameters. Production keeps the defaults.

**`SecretStr` appears in a log**: pass the raw secret only to the hasher; never
log the form model or its fields.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/auth.py src/todo_web/forms.py src/todo_web/domain.py tests
$ git commit -m "Hash passwords and validate signup"
```

Next, a session keeps a signed-in person signed in.

Next: [sessions and login](/learn-py-web/part-6/sessions-and-login/).
