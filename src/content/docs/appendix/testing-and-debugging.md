---
title: Testing and debugging
description: The test layers, fixtures, tracebacks, and the fastest way to find a failure.
---

The app has four test layers. Each layer answers a different question, and a
failure should point at the layer that broke.

## The layers

| Layer | Question | Example |
|---|---|---|
| unit | does the rule work? | `clean_title` trims and rejects |
| model | does the data shape hold? | a row becomes a `Todo` |
| router | does Flask wire it? | `POST /todos` returns `303` |
| end-to-end | does the process work? | restart, concurrency, escaping |

Use the smallest layer that can prove the behavior. A form rule does not need a
socket. A restart test does.

## Fixtures

A fixture is setup shared by tests. The app uses:

- `settings`: a temporary database and a test secret.
- `client`: Flask's test client.
- `db`: the database attached to the app.
- `live`: a threaded server on port 0.
- `clock`: a fake clock for expiry and rate limits.
- `hasher`: fast Argon2 parameters for tests.
- `mailer`: a recording mailer.

Fixtures keep tests short without hiding the setup. If a fixture grows complex,
move the helper to a support module and test it.

## A traceback

Read the last line first. It names the exception. Then read the file and line
above it; that is where the failure happened. The lines above show how the code
arrived there.

```console
$ uv run pytest
...
E   assert 422 == 303
```

If the test ran, the code works but disagrees with the expectation. If the test
did not run, the import or collection failed. Fix the first error, not the last.

## A Pydantic error

```console
$ uv run pytest
...
E   pydantic_core._pydantic_core.ValidationError: 1 validation error for TodoForm
E   title
E     Value error, Task cannot be empty.
```

The field is `title`; the message follows the field. The route maps that to a
short message beside the input. A test can inspect `exc.errors()` when the exact
message matters.

## A Flask test

```python
def test_health(client) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.text == "ok"
```

The test client does not open a port. Use it for routes, forms, headers, and
error pages.

## An end-to-end test

```python
with live.client() as client:
    response = client.post("/todos", data={"title": "over the socket"})
```

The live server is for process-level promises: a restart, a concurrent write, a
real cookie jar. Keep the number of these tests small.

## Debugging a running app

- Run `uv run python -m todo_web` and read the server log.
- Use the browser's Network tab to see status codes and redirects.
- Add a temporary `print` in a view, then remove it.
- Use `pdb` only after a test fails; `breakpoint()` stops the process.
- For a database question, open the file with `sqlite3` and run the query.

## Common failures

**`ModuleNotFoundError`**: wrong folder, missing dependency, or a package not
installed. Run `uv sync`.

**`RuntimeError: Working outside of application context`**: a helper calls
`current_app` without a request or app context. Call it inside a view or a test
client request.

**`database is locked`**: a writer held the database too long. Keep transactions
short and use the busy timeout.

**A test passes alone but fails in the suite**: shared state. Use a fresh
database and a fresh app per test.

Next: [performance and profiling](/learn-py-web/appendix/performance-and-profiling/).
