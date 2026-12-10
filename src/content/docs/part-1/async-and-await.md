---
title: Async and await
description: Run several I/O waits at once with coroutines, the event loop, and gather.
---

A normal function runs to completion before the next line. An async function
can pause at an `await`, let another task run, and continue when the I/O is
ready.

## New words

| Word | Meaning |
| --- | --- |
| coroutine | a function declared with `async def` |
| event loop | the scheduler that runs coroutines |
| await | pause here and let the loop run something else |
| TaskGroup | a structured way to run several coroutines together |

## The smallest coroutine

<!-- no-verify: standalone example -->
```python
import asyncio


async def greet(name: str) -> str:
    await asyncio.sleep(0.1)
    return f"Hello, {name}!"


print(asyncio.run(greet("Ada")))
```

`asyncio.run` starts an event loop, runs the coroutine, and closes the loop.
The `await asyncio.sleep(0.1)` does not block the thread; it tells the loop that
this task is waiting.

## Several waits at once

<!-- no-verify: standalone example -->
```python
import asyncio
import time


async def fetch(name: str) -> str:
    await asyncio.sleep(1)
    return name


async def main() -> None:
    started = time.perf_counter()
    async with asyncio.TaskGroup() as group:
        one = group.create_task(fetch("one"))
        two = group.create_task(fetch("two"))
    print(one.result(), two.result(), round(time.perf_counter() - started, 1))


asyncio.run(main())
```

The output is `one two 1.0`. Both sleeps overlap. A sequential version takes two
seconds.

## Async is not a faster function

Async helps when the work waits on I/O: a network call, a database, a file, or a
timer. It does not make CPU-bound work faster. Hashing a password and resizing an
image still occupy a CPU; run those in a threadpool or a process.

<!-- no-verify: standalone example -->
```python
from asyncio import to_thread


def hash_password(password: str) -> str:
    ...


async def create_user(password: str) -> str:
    return await to_thread(hash_password, password)
```

The event loop stays free while the thread hashes.

## The test

Async tests are still pytest tests. The app's `pyproject.toml` sets
`asyncio_mode = "auto"`, so an `async def test_...` is collected without a
decorator.

<!-- no-verify: standalone example -->
```python
async def test_fetch_returns_the_name() -> None:
    assert await fetch("Ada") == "Ada"
```

## When not to use it

The web app's database layer is async, but a small script that reads one file
does not need an event loop. Use async at the edge where many waits overlap:
web requests, API clients, and background workers.

## The loop is not a thread

An event loop runs on one thread. When one task waits, the loop runs another
task. It does not run two Python functions at the same instant. That is why a
CPU-bound function still needs a thread or a process. The win is concurrency of
waits, not parallel arithmetic.

## A common mistake

Calling a blocking function inside an async view stops every task on the loop.
A synchronous database driver, a `time.sleep`, or a CPU-heavy hash is enough.
Use an async driver or `to_thread`.

Next: [Modules and packages](/learn-py-web/part-1/modules-and-packages/).
