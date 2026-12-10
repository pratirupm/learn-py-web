---
title: Threads, processes, and queues
description: Protect shared state with a lock and pass work through a queue.
---

A web server handles more than one request at a time. In Python that usually
means threads. Threads share memory, which is useful and dangerous: two threads
can read and write the same value and lose an update. This page builds the two
tools that prevent that: a lock and a queue.

## New words

| Word | Meaning |
|---|---|
| thread | a path of execution inside one process |
| GIL | the global interpreter lock in the default Python build |
| race condition | a result that depends on timing |
| lock | a way to let one thread enter a critical section |
| critical section | code that must not run in two threads at once |
| queue | a thread-safe line of work |
| producer | a thread that puts work on a queue |
| consumer | a thread that takes work off a queue |

## The race

```python title="tests/test_concurrency.py"
from first_python.concurrency import Counter

import threading


def test_counter_is_thread_safe() -> None:
    counter = Counter()
    threads = [threading.Thread(target=counter.add_many, args=(10_000,)) for _ in range(2)]

    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert counter.value == 20_000
```

Without a lock, the counter does three steps: read, add, write. A second thread
can read the old value between them. On a modern CPython build, `+= 1` is fast
enough that the test can pass by luck. The example below makes the window
visible with `sleep(0)`, which yields to the other thread. Remove the lock and
run the test a few times; the total drops below 20,000.

```python title="src/first_python/concurrency.py"
import threading
import time


class Counter:
    def __init__(self) -> None:
        self.value = 0
        self._lock = threading.Lock()

    def add_many(self, count: int) -> None:
        for _ in range(count):
            with self._lock:
                current = self.value
                time.sleep(0)
                self.value = current + 1
```

The lock makes the read, the yield, and the write one step. Without it, the
second thread can read the same `current` value and overwrite the first write.

Run the test a few times. It should stay at 20,000.

## A queue

A queue is a thread-safe line. Producers put work in; consumers take it out.

```python title="src/first_python/concurrency.py"
from queue import Queue


def double_all(numbers: list[int]) -> list[int]:
    jobs: Queue[int | None] = Queue()
    results: list[int] = []

    for number in numbers:
        jobs.put(number)
    jobs.put(None)

    def worker() -> None:
        while True:
            item = jobs.get()
            try:
                if item is None:
                    return
                results.append(item * 2)
            finally:
                jobs.task_done()

    thread = threading.Thread(target=worker)
    thread.start()
    thread.join()
    jobs.join()
    return results
```

The sentinel `None` tells the worker to stop. `task_done()` and `join()` let the
producer wait until every item has been processed. In the app, the queue is a
teaching tool; the database and the web server provide the real concurrency.

## The GIL

The default Python build has a global interpreter lock. Only one thread runs
Python bytecode at a time. Threads still help when a thread waits on a network,
a disk, or a database. For CPU-heavy work, use `ProcessPoolExecutor`; each
process has its own interpreter and its own GIL.

Python 3.14 also has a free-threaded build. It is a separate interpreter, and
the book does not assume it. The default build is the one you installed.

## When to use what

| Work | Tool |
|---|---|
| waiting on a database | threads |
| waiting on a network | threads |
| pure Python CPU work | processes |
| handing work between threads | `queue.Queue` |
| handing work between processes | `multiprocessing.Queue` |

Python has no language-level channels. A `queue.Queue` is the closest thread
tool: it blocks when empty, can be bounded, and has `task_done()`/`join()`.
`asyncio.Queue` is the async counterpart. Neither supports Go's `select` over
several queues; use one queue or timeouts.

## If something went wrong

**The counter test is flaky**: the lock is missing or wraps too little of the
critical section.

**The worker never stops**: the sentinel is missing or the worker returns
without calling `task_done()`.

**`RuntimeError: cannot join current thread`**: a thread is joining itself.
Join from the thread that started it.

**`BrokenProcessPool`**: a worker process died. Guard process code with
`if __name__ == "__main__":` and send picklable values.

## Save this step

```console
$ git add src/first_python/concurrency.py tests/test_concurrency.py
$ git commit -m "Make shared state thread-safe"
```

That is the end of First Python. The next part starts the real project.

Next: [the first app test](/learn-py-web/part-2/the-first-app-test/).
