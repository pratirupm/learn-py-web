---
title: Ship the app
description: Run the checks, start waitress, write the README, and mark the release.
---

A working app on your machine is a good start. This is a release step: it adds
no new behavior. A shipped app has a repeatable check, a production server, a
README someone else can follow, and a tag that marks the state. This page is short on new Python and long on evidence.

## New words

| Word | Meaning |
|---|---|
| format check | confirm the formatter would make no changes |
| lint | find style and correctness problems |
| type check | confirm the hints agree with the code |
| audit | check dependencies for known vulnerabilities |
| tag | a named Git commit |
| graceful shutdown | stop accepting work and finish in-flight requests |

## The checks

From the project folder:

```console
$ uv format --check
$ uv run ruff check
$ uv check
$ uv run pytest --cov --cov-fail-under=90
$ uv audit
```

The first reports that the files are already formatted; uv 0.13 also prints a
preview-command warning. Ruff reports style and correctness issues. `uv check` runs ty over the package. Pytest runs the suite
with branch coverage and fails below 90 percent. `uv audit` checks the locked
versions against known advisories.

A healthy run looks like this:

```console
$ uv run pytest --cov --cov-fail-under=90
48 passed
Required test coverage of 90% reached. Total coverage: 93.20%
```

The exact count and percentage will differ as the app grows. The point is that
the command is repeatable and the result is visible.

## The production server

Waitress is a pure-Python WSGI server. It runs one process with four threads:

```python title="src/todo_web/__main__.py"
import logging

from waitress import serve

from . import create_app
from .config import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings)
    logging.getLogger("todo_web").info(
        "listening on http://127.0.0.1:%s", settings.port
    )
    serve(app, host="127.0.0.1", port=settings.port, threads=4)


if __name__ == "__main__":
    main()
```

Start it:

```console
$ DATABASE_PATH=todos.db uv run python -m todo_web
```

Open `http://127.0.0.1:3000`. Stop it with `Ctrl+C`; waitress finishes in-flight
requests before it exits.

## The README

A README answers three questions: what is this, how do I run it, and how do I
check it. The reference README is short:

```markdown title="README.md"
# todo-web

A server-rendered todo app in Python, built one test at a time.
```

Add the run command, the environment variables, the route table, and the test
command. Copy the shape, not the exact words.

## A final manual pass

Automated tests do not see layout, color, or focus. Do this once with a fresh
database:

1. Run the app and open `http://127.0.0.1:3000`.
2. Add three tasks, including one with a long title.
3. Toggle one, edit another, delete the third.
4. Follow each filter and check the counts.
5. Stop the server, start it again, and confirm the tasks are still there.
6. Repeat the click-through at phone width, with JavaScript disabled.

If all six pass, the single-user app is done.

## Logging and errors

The app logs startup and unexpected errors. It never logs a password, a session
token, or a form body. A `500` response is generic; the traceback goes to the
log. In development, Flask's debug page is allowed. In production, it is not.

Add a small logging module. It assigns a request id, logs one line per request,
and sends `no-store` for dynamic pages:

```python title="src/todo_web/log.py"
import logging
import time
import uuid

from flask import Flask, Response, g, request


def configure(settings) -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def install_request_logging(app: Flask) -> None:
    @app.before_request
    def start_request() -> None:
        g.request_id = uuid.uuid4().hex[:12]
        g.request_started = time.perf_counter()

    @app.after_request
    def finish_request(response: Response) -> Response:
        rid = getattr(g, "request_id", "-")
        response.headers["X-Request-ID"] = rid
        if not request.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store"
            logging.getLogger("todo_web").info(
                "request %s %s %s", request.method, request.path, response.status_code
            )
        return response
```

Call both from the factory:

```python title="src/todo_web/__init__.py"
from . import log

log.configure(current_settings)
...
log.install_request_logging(app)
```

The requests are logged by `configure`; the `no-store` rule is installed by the
request hook. The reference module also redacts sensitive fields and supports
JSON output.

The production settings come from the environment:

```console
$ APP_ENV=production SECRET_KEY=... BASE_URL=https://example.com \
    DATABASE_PATH=/var/lib/todo/todos.db uv run python -m todo_web
```

`SECRET_KEY` must be long and private. `BASE_URL` is the public address used in
reset links later. `SECURE_COOKIES=true` is for an HTTPS deployment.

## If something went wrong

**`uv format --check` prints a diff**: run `uv format`, then run the check again.

**Ruff or ty reports a problem**: fix it; do not add a blanket ignore. A narrow
ignore needs a comment that explains why.

**Waitress cannot find the package**: run the command from the project folder, or
install the project with `uv sync`.

**Port 3000 is busy**: use `PORT=3001` and open the matching URL.

## Save this step

```console
$ git add README.md pyproject.toml uv.lock
$ git commit -m "Document and ship the app"
$ git tag first-release
```

The tag is a name for this state. `git tag` lists it; `git show first-release`
shows the commit. Tags mark a version you might want to return to.

<details>
<summary>Where would this go in production?</summary>

Bind to `127.0.0.1`, put a reverse proxy in front for TLS, run the process under
a supervisor, and back up the SQLite file. Those are operations topics. The
performance appendix covers the measurements; the security part covers cookies
and headers.

</details>

The single-user app is complete. Next, it grows accounts and security.

Next: [accounts and the schema](/learn-py-web/part-6/accounts-and-the-schema/).
