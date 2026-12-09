---
title: The standard library toolkit
description: pathlib, json, datetime, secrets, hashlib, and the tools the app leans on.
---

Python ships with a large standard library. The app uses a small part of it:
paths, JSON, time, secure tokens, and hashes. Learning these modules now means
the app chapters can stay about the app.

## New words

| Word | Meaning |
|---|---|
| `pathlib` | object-oriented file paths |
| JSON | a text format for structured data |
| UTC | the time standard used for storage |
| `secrets` | cryptographically secure random values |
| `hashlib` | one-way fingerprints of bytes |

## Paths

`pathlib.Path` is easier to read than string paths.

```python title="src/first_python/toolkit.py"
from pathlib import Path


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")
```

`read_text` opens, reads, and closes the file. The `encoding="utf-8"` argument
avoids a platform default that may not be UTF-8.

## JSON

JSON stores lists, dictionaries, strings, numbers, booleans, and `null`.

```python title="src/first_python/toolkit.py"
import json
from pathlib import Path


def load_config(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_config(path: Path, data: dict[str, object]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
```

`json.loads` reads text. `json.dumps` writes text. The `indent=2` argument makes
the file readable by a person.

## Time

Store timestamps as integers. Use UTC so a server in another time zone does not
change the meaning.

```python title="src/first_python/toolkit.py"
from datetime import UTC, datetime


def now_seconds() -> int:
    return int(datetime.now(UTC).timestamp())


def format_time(seconds: int) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%d %H:%M UTC")
```

The app stores `created_at`, `expires_at`, and `used_at` as integer seconds.
Formatting happens only when a page displays a time.

## Secure tokens

`random` is for games and sampling. It is not safe for passwords or sessions.
Use `secrets`.

```python title="src/first_python/toolkit.py"
import secrets


def new_token() -> str:
    return secrets.token_urlsafe(32)
```

`token_urlsafe` returns text that is safe in a URL and a cookie. Thirty-two
bytes is enough entropy for a session token.

## Hashes

A hash is a one-way fingerprint. The app stores a hash of a session token, not
the token itself.

```python title="src/first_python/toolkit.py"
import hashlib


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
```

The same input always produces the same hash. A different input should produce a
different one. A hash is not encryption; you cannot turn it back into the input.

## The behavior

Write tests for the token and the hash. A token should be long and different each
time; a hash should be stable.

```python title="tests/test_toolkit.py"
from first_python.toolkit import new_token, sha256_hex


def test_tokens_are_unique() -> None:
    assert new_token() != new_token()


def test_hash_is_stable() -> None:
    first = sha256_hex("hello")
    second = sha256_hex("hello")
    assert first == second
    assert len(first) == 64
```

Run the tests. They pass. The app uses the same functions for sessions and reset
links.

## If something went wrong

**`FileNotFoundError`**: the path does not exist. Check the working directory.

**`json.JSONDecodeError`**: the file is not valid JSON. Look at the line and
column in the message.

**`TypeError: Object of type datetime is not JSON serializable`**: convert the
datetime to a string or an integer before calling `json.dumps`.

## Save this step

```console
$ git add src/first_python/toolkit.py tests/test_toolkit.py
$ git commit -m "Use the standard library toolkit"
```

Next, threads and queues let one process do more than one thing at a time.

Next: [threads, processes, and queues](/learn-py-web/part-1/threads-processes-queues/).
