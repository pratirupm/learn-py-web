---
title: Advanced async patterns
description: Use TaskGroup, timeouts, cancellation, and threadpools deliberately.
---

The app uses async at the HTTP and database edges. These patterns cover the
places where async gets sharp.

## TaskGroup

`asyncio.TaskGroup` runs several tasks and cancels the rest if one fails. It is
the structured replacement for `gather` when you want all-or-nothing behavior.

```python
async with asyncio.TaskGroup() as group:
    users = group.create_task(fetch_users())
    tasks = group.create_task(fetch_tasks())
```

## Timeouts

```python
async with asyncio.timeout(2):
    await call_a_slow_service()
```

A timeout raises `TimeoutError`. Catch it at the edge and return a domain error.

## Cancellation

A cancelled task receives `CancelledError`. Do not swallow it. Clean up with
`finally`, then let it propagate.

## Blocking calls

`await to_thread(blocking_function, argument)` keeps the loop free. Use it for
Argon2, image work, and any library that only has a synchronous API.

## Testing

Use `pytest-asyncio` in auto mode. Prefer `httpx.AsyncClient` with
`ASGITransport` for routes and direct service calls for business rules. Never
call `asyncio.run` inside an async test.

Next: [Performance and profiling](/learn-py-web/appendix/performance-and-profiling/).
