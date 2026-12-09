---
title: Errors become responses
description: Give expected failures a type, a status, and a quiet page.
---

A missing task is not a crash. A wrong method is not a bug in the server. These
are expected outcomes, and the app should answer them with a status and a short
page. Flask gives us error handlers for exactly this.

## New words

| Word | Meaning |
|---|---|
| exception | an object that interrupts normal flow |
| error handler | a function that turns an exception into a response |
| `404` | the requested row or page does not exist |
| `405` | the path exists, but not for this method |
| `500` | the server failed unexpectedly |

## An error type

`src/todo_web/errors.py` defines one exception for expected failures:

```python title="src/todo_web/errors.py"
class AppError(Exception):
    status_code = 500
    message = "Something went wrong."

    def __init__(
        self, status_code: int | None = None, message: str | None = None
    ) -> None:
        if status_code is not None:
            self.status_code = status_code
        if message is not None:
            self.message = message
        super().__init__(self.message)


class NotFound(AppError):
    status_code = 404
    message = "not found"
```

The status and the public message live on the class. A caller raises
`NotFound()` and the handler knows what to do.

## The response helper

```python title="src/todo_web/errors.py"
def _response(status: int, message: str) -> tuple[Response, int]:
    request_id = getattr(g, "request_id", None)
    return (
        Response(
            str(error_page(status, message, request_id=request_id)),
            status=status,
            mimetype="text/html",
        ),
        status,
    )
```

The module imports `g`, `Response`, and `error_page`; the helper adds the
request id to the page, not to the status line.

## The handlers

```python title="src/todo_web/errors.py"
from flask import Flask


def register(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(error: AppError) -> tuple[Response, int]:
        return _response(error.status_code, error.message)

    @app.errorhandler(404)
    def handle_not_found(_error: Exception) -> tuple[Response, int]:
        return _response(404, "not found")

    @app.errorhandler(405)
    def handle_method_not_allowed(error: Exception) -> tuple[Response, int]:
        response, status = _response(405, "method not allowed")
        valid_methods = getattr(error, "valid_methods", None)
        if valid_methods:
            response.headers["Allow"] = ", ".join(valid_methods)
        return response, status
```

Add `from . import errors` and `errors.register(app)` to `create_app`. The app
handler catches `NotFound` and any other `AppError`. The `404` handler catches
unknown routes. The `405` handler keeps the `Allow` header, which tells a client
which methods the path accepts.

## The behavior

An unknown route returns `404`. `GET /todos` returns `405`, because the path only
accepts `POST`. A missing row returns `404`.

```python title="tests/test_router.py"
def test_unknown_routes_and_wrong_methods(client) -> None:
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert "not found" in response.text

    response = client.get("/todos")
    assert response.status_code == 405
    assert response.headers["Allow"]
    assert client.post("/").status_code == 405
```

The body is a small HTML page, not Flask's default debug page. The page has the
same layout as the rest of the app.

## Missing rows

The toggle route checks the affected count:

```python title="src/todo_web/web.py"
affected = get_db().queries.toggle_todo(todo_id=todo_id)
if affected == 0:
    raise NotFound()
```

PugSQL's `:affected` returns the number of changed rows. Zero means the id did
not exist. The route raises the same `404` for a missing row and a row that
belongs to someone else; later, that sameness is a security property.

## The unexpected case

An exception that is not an `AppError` should not show a stack trace to a
visitor. Register a `500` handler that logs the exception and returns a generic
page. In development, Flask's debug page is useful; in production, it is a leak.

```python title="src/todo_web/errors.py"
@app.errorhandler(500)
def handle_server_error(_error: Exception) -> tuple[Response, int]:
    log.exception("unhandled server error")
    return _response(500, "Something went wrong.")
```

A database that cannot get its lock is a temporary failure, not a bug. Map the
SQLite busy error to `503` and keep every other database error a `500`:

```python title="src/todo_web/errors.py"
from sqlalchemy.exc import OperationalError


@app.errorhandler(OperationalError)
def handle_database_busy(error: OperationalError) -> tuple[Response, int]:
    if "locked" not in str(error).lower():
        log.error("database error")
        return _response(500, "Something went wrong.")
    log.warning("database busy")
    response, status = _response(503, "The database is busy. Try again.")
    response.headers["Retry-After"] = "1"
    return response, status
```

The log has the traceback. The visitor gets one sentence. Later, a request id
helps support connect a report to the log line.

## If something went wrong

**The custom page does not appear**: the handler is registered on a different
app object, or the exception is a `HTTPException` handled by Flask first.

**`405` loses the `Allow` header**: the custom handler replaced the response
without copying `valid_methods`.

**A missing row is a `500`**: the route assumed the row existed. Use the
affected count or a `None` check and raise `NotFound`.

## Save this step

```console
$ git add src/todo_web/errors.py src/todo_web/web.py tests/test_router.py
$ git commit -m "Turn errors into responses"
```

Next, the app gets the rest of the todo loop: read, toggle, and delete.

Next: [read, toggle, delete](/learn-py-web/part-4/read-toggle-delete/).
