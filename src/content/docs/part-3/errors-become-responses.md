---
title: Errors become responses
description: Map domain errors to HTML, add request ids, and keep 500s useful.
---

An expected failure is not a crash. A missing task is a 404. Bad input is a 422.
An unexpected exception is a 500 with a request id.

## New words

| Word | Meaning |
| --- | --- |
| exception handler | code that turns an exception into a response |
| request id | a short value that ties a response to its log line |
| 404 | the resource does not exist |
| 500 | the server failed unexpectedly |

## The error page

<!-- no-verify: simplified error page -->
```python title="src/todo_web/web/components/layout.py"
def error_page(
    status: int, message: str, request_id: str | None = None, *, token: str = ""
) -> Element:
    content: list[Element] = [
        h1(class_="h3 fw-semibold mb-3")[f"Error {status}"],
        div(
            class_="alert alert-danger" if status >= 500 else "alert alert-secondary",
            role="alert",
        )[message],
    ]
    if request_id:
        content.append(
            div(class_="d-flex flex-wrap align-items-center gap-2 mt-3")[
                p(class_="small text-body-secondary mb-0")[
                    "Request ",
                    code(id="request-id")[request_id],
                ],
            ]
        )
    return page(f"Error {status}", content, token=token, shell="narrow")
```

The request id is visible on the page. The same id is in the log line. A person
can report it, and you can find the request.

## The handler

<!-- verify: src/todo_web/__init__.py -->
```python title="src/todo_web/__init__.py"
@app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> Response:
        status_code = 400
        code = "error"
        for kind, value in STATUS_FOR.items():
            if isinstance(exc, kind):
                status_code = value
                code = CODE_FOR[kind]
                break
        message = str(exc) or "Request failed."
        if _wants_json(request):
            body: dict[str, object] = {"error": {"code": code, "message": message}}
            if isinstance(exc, InvalidInput):
                body["error"] = {"code": code, "message": message, "fields": exc.errors}
            return JSONResponse(body, status_code=status_code)
        return HTMLResponse(
            str(error_page(status_code, message, _request_id(request), token=_csrf(request))),
            status_code=status_code,
        )
```

The same domain error becomes HTML for `/tasks` and JSON for `/api/v1/tasks`.
The handler decides from the path. The service stays unaware.

## Request ids

<!-- verify: src/todo_web/log.py -->
```python title="src/todo_web/log.py"
class RequestContextMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        incoming = request.headers.get("x-request-id", "")
        request_id = incoming if incoming.isalnum() and len(incoming) <= 64 else uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception(
                "unhandled error",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": _log_path(request.url.path),
                },
            )
            raise
        duration = round((time.perf_counter() - started) * 1000, 1)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": _log_path(request.url.path),
                "status": response.status_code,
                "duration_ms": duration,
            },
        )
        return response
```

The middleware accepts a safe incoming id or generates one. It adds the header
to the response and logs one structured line. Reset paths are redacted before
they reach the log.

## The test

<!-- verify: tests/test_web_tasks.py -->
```python title="tests/test_web_tasks.py"
async def test_missing_task_pages(auth_client, user) -> None:
    for path in ["/tasks/9999/edit", "/tasks/9999/delete"]:
        response = await auth_client.get(path)
        assert response.status_code == 404
        assert "does not exist" in response.text
```

```console
$ uv run pytest tests/test_web_tasks.py -q
..........                                                               [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Map domain errors to HTML responses"
```

Next, the rest of the todo loop: toggle, edit, and delete.

## The 500 path

An unexpected exception is logged with the request id and returned as a 500
page. The page does not show a traceback, a path, or a secret. The log has the
traceback and the same id.

The handler is a safety net, not a control flow tool. If a failure is expected,
raise a domain error and map it. If it is not expected, let the 500 path catch
it.

## Check yourself

Request a page that raises an unexpected error in a test. The response is 500,
the page has no traceback, and the log has the request id. Then request an
unknown task. The response is 404 and the page explains the next step.

The difference is the contract: expected failures get a useful page; unexpected
failures get a safe page and a log.

Next: [Read, toggle, delete](/learn-py-web/part-4/read-toggle-delete/).
