---
title: Background jobs
description: Move slow work out of the request without lying to the user.
---

A request should do the work it promises and return. Email, thumbnails, and
exports belong in a worker.

## The shape

1. The request writes a job row in the same transaction as the business change.
2. A worker takes the oldest unfinished job.
3. The worker retries with a delay on failure.
4. The job records success or a final failure.

The first step is the important one. If the request commits the task and then
crashes before enqueueing, the job is lost. An outbox row in the same transaction
cannot be lost.

## A small table

```sql
CREATE TABLE jobs (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    payload TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    run_at INTEGER NOT NULL,
    finished_at INTEGER
);
```

The worker claims a job with `UPDATE ... WHERE finished_at IS NULL RETURNING ...`
inside a transaction. That is enough for one worker process.

## Libraries

`arq`, `RQ`, and Celery add retries, schedules, and visibility. They also add a
broker such as Redis. Start with the table and one worker loop; move to a library
when you need its features, not before.

## Tests

Test the service that creates the job and the worker function that handles it.
Use a fake clock and a temporary database. Do not sleep in tests.

Next: [HTMX](/learn-py-web/appendix/htmx/).
