---
title: From the outside
description: Run the app on a real socket, restart it, and send twenty writes at once.
---

The test client is fast and precise, but it is not the network. A real server
opens a socket, parses HTTP, handles several connections, and shuts down. This
page tests those things on purpose.

The end-to-end suite starts the app on a free local port, sends requests with an
HTTP client, and stops the server. It also restarts the app on the same database
and sends twenty writes at the same time.

## New words

| Word | Meaning |
| --- | --- |
| end-to-end | a test that uses the whole app over a socket |
| socket | an operating-system endpoint for network traffic |
| port | the number that identifies a listener on a host |
| restart | stop the process and start it again on the same data |
| concurrency | more than one request in flight |
| WAL | SQLite's write-ahead log, which lets readers and a writer work together |
| busy timeout | how long a writer waits for a lock before failing |

## Add the HTTP client

```console
$ uv add --dev httpx
$ touch tests/__init__.py
```

`httpx` is the client used for the socket tests. The empty `tests/__init__.py`
makes `from .support import LiveServer` work inside the test package.

## A real server in the test

The helper uses Werkzeug's `make_server` on port 0. Port 0 asks the operating
system for a free port; the test reads the actual number back.

```python title="tests/support.py"
import threading
import time

import httpx
from werkzeug.serving import make_server


class LiveServer:
    def __init__(self, app) -> None:
        self.server = make_server("127.0.0.1", 0, app, threaded=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        self._wait_until_ready()

    def _wait_until_ready(self) -> None:
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            try:
                if httpx.get(f"{self.url}/health", timeout=0.2).status_code == 200:
                    return
            except httpx.HTTPError:
                time.sleep(0.01)
        raise RuntimeError("server did not become ready")

    def client(self) -> httpx.Client:
        return httpx.Client(base_url=self.url, follow_redirects=False, timeout=5)

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
```

Add the fixture to `tests/conftest.py`:

```python title="tests/conftest.py"
import pytest

from .support import LiveServer


@pytest.fixture
def live(app):
    server = LiveServer(app)
    yield server
    server.stop()
```

`threaded=True` lets the server handle concurrent requests. The readiness loop
asks `/health` until the server answers, with a short timeout. The test never
sleeps for a fixed number of seconds.

## The behavior

A task created over the socket survives a restart. Twenty concurrent creates
all succeed, and every title is in the list.

```python title="tests/test_e2e.py"
from concurrent.futures import ThreadPoolExecutor

import httpx

from todo_web import create_app

from .support import LiveServer


def test_data_survives_a_restart(live, app) -> None:
    settings = app.extensions["settings"]

    with live.client() as client:
        client.post("/todos", data={"title": "persisted task"})

    live.stop()

    second_app = create_app(settings)
    second_server = LiveServer(second_app)
    try:
        with second_server.client() as client:
            assert "persisted task" in client.get("/").text
    finally:
        second_server.stop()
        second_app.extensions["db"].close()
```

The database file is the only state that crosses the restart. If the title is
still there, the store and the server are doing their jobs.

## Twenty writers

```python title="tests/test_e2e.py"
def test_concurrent_creates_lose_no_writes(live) -> None:
    def create(index: int) -> int:
        response = httpx.post(
            f"{live.url}/todos",
            data={"title": f"concurrent-{index}"},
            follow_redirects=False,
            timeout=10,
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(create, range(20)))

    assert statuses == [303] * 20

    with live.client() as client:
        body = client.get("/").text

    for index in range(20):
        assert f"concurrent-{index}" in body
```

SQLite allows one writer at a time. WAL lets readers continue while a writer
works. The `busy_timeout` makes a writer wait for the lock instead of failing
immediately. The test proves that the combination does not lose a write.

## Escaping and methods over the socket

The same suite checks that a script tag is escaped and that a wrong method is
rejected:

```python title="tests/test_e2e.py"
def test_escaping_over_a_socket(live) -> None:
    payload = "<script>alert(1)</script>"
    with live.client() as client:
        client.post("/todos", data={"title": payload})
        body = client.get("/").text

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in body
    assert payload not in body
```

The test client would catch the same mistake, but the end-to-end test proves the
response survived the socket and the server.

## Why not test everything this way?

A socket test is slower and has more failure modes: a busy port, a firewall, a
slow start. Use the test client for routes and forms; use the live server for
process-level promises such as restart and concurrency. That split keeps the
suite quick and the failures pointed at the right layer.

## If something went wrong

**`server did not become ready`**: the app failed at startup, or `/health`
returns an error. Run the app directly and read the traceback.

**`Address already in use`**: a fixed port is still held. Use port 0, as the
helper does.

**`database is locked`**: a writer waited longer than the busy timeout. Keep
transactions short and raise the timeout only with evidence.

**A concurrent create returns `500`**: check the server log. The request may
have reached a closed engine or a missing database path.

## Save this step

```console
$ git add tests/__init__.py tests/conftest.py tests/support.py tests/test_e2e.py
$ git commit -m "Test the app over HTTP"
```

Next, the plain page becomes a page a person can use on a phone.

Next: [make it usable](/learn-py-web/part-5/make-it-usable/).
