---
title: Production logs
description: Emit one JSON line per request and keep secrets out of the log.
---

A production log is read by a machine first. One JSON object per line is easier
to filter, count, and ship than a paragraph.

## New words

| Word | Meaning |
| --- | --- |
| structured log | a log line with named fields instead of one string |
| request id | a value that ties a response to its log line |
| redaction | removing secrets before they reach a log |
| log level | how serious an event is: debug, info, warning, error |

## The JSON formatter

<!-- verify: src/todo_web/log.py -->
```python title="src/todo_web/log.py"
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            key: value
            for key, value in record.__dict__.items()
            if key not in _RESERVED and not key.startswith("_")
        }
        payload["level"] = record.levelname.lower()
        payload["event"] = record.getMessage()
        return json.dumps(payload, default=str, separators=(",", ":"))
```

The request middleware adds `request_id`, `method`, `path`, `status`, and
`duration_ms`. A line looks like this:

```json
{"request_id":"4f1c...","method":"GET","path":"/tasks","status":200,"duration_ms":3.2,"level":"info","event":"request"}
```

## What never goes in the log

The app logs the method, path, status, duration, and request id. It does not log
request bodies, passwords, session tokens, CSRF tokens, or API tokens. The error
page shows the request id, not a traceback.

## The test

<!-- verify: tests/test_log.py -->
```python title="tests/test_log.py"
def test_json_formatter_includes_extra_fields() -> None:
    formatter = JsonFormatter()
    record = logging.LogRecord(
        "todo_web.request", logging.INFO, __file__, 1, "request", (), None
    )
    record.request_id = "abc"
    record.status = 200
    payload = formatter.format(record)
    assert '"request_id":"abc"' in payload
    assert '"status":200' in payload
    assert '"event":"request"' in payload
```

```console
$ uv run pytest tests/test_log.py -q
..                                                                       [100%]
```

## In the container

Set `LOG_FORMAT=json`. The container writes to stdout; Podman and Caddy keep the
streams. Use `podman logs` while debugging and a log collector in production.

```console
$ podman logs todo-web_app_1 | tail -1
{"request_id":"...","method":"GET","path":"/health","status":200,"duration_ms":1.4,"level":"info","event":"request"}
```

## Save this step

```console
$ git add .
$ git commit -m "Add structured production logs"
```

Next, migrate a deployed database without losing data.

## What to log

Log the request method, path, status, duration, and request id. Log errors with
the same id. Do not log bodies, passwords, cookies, or tokens.

A log line should answer a question: which request was slow, which one failed,
and which user saw the error page. The request id ties the answer together.

A log line is not a metric. If you need p95 latency, count the `duration_ms` values over a window. If you need an alert, watch the error rate and the health check, not a single line.

The request log is one line per request, not one line per query. Database query logging belongs behind a debug flag and never in production by default. A query log can contain user data in the bound parameters.

Next: [Migrate the deployed database](/learn-py-web/part-8/migrate-the-deployed-database/).
