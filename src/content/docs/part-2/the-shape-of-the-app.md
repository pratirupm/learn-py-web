---
title: The shape of the app
description: Keep routers thin, services HTTP-agnostic, and SQL in one place.
---

The app will have two front doors. `/tasks` returns HTML. `/api/v1/tasks`
returns JSON. They must not duplicate the todo rules.

## The layers

```text
web router (HTML) ─┐
                   ├─> services/* ─> queries/*.sql ─> async DB
api router (JSON) ─┘
```

- A **router** parses HTTP and renders a response.
- A **service** holds a business rule and never imports FastAPI.
- A **query** holds SQL and never renders anything.
- A **model** describes data shared by every layer.

## One service, two callers

<!-- verify: src/todo_web/services/tasks.py -->
```python title="src/todo_web/services/tasks.py"
async def list_tasks(
    session: AsyncSession, *, user_id: int, status: TaskFilter = TaskFilter.all
) -> list[Task]:
    done = None if status is TaskFilter.all else status is TaskFilter.done
    rows = await QUERIES["list_tasks"].execute(
        session, user_id=user_id, done=int(done) if done is not None else None
    )
    return [_task(row) for row in rows]
```

The web route will render the returned models. The API route will serialize the
same models. Neither route writes SQL.

## Why not put the rule in the route?

If the web route filtered tasks and the API route filtered them too, one of them
would eventually forget the owner check. A service function is the only place
where the rule lives. A test can call it directly without a browser or a JSON
client.

## Errors are not HTTP

<!-- verify: src/todo_web/errors.py -->
```python title="src/todo_web/errors.py"
class DomainError(Exception):
    """Base class for expected application errors."""


class NotFound(DomainError):
    pass


class InvalidInput(DomainError):
    def __init__(self, errors: dict[str, str]) -> None:
        super().__init__(next(iter(errors.values()), "Invalid input"))
        self.errors = errors
```

A service raises `NotFound`. The web adapter turns that into an HTML 404 page.
The API adapter turns it into a JSON `not_found` body. The service does not know
which one happened.

## The rule to keep

When a new behavior arrives, ask: is this a business rule, an HTTP detail, or a
query? Put it in exactly one layer. The rest of the book follows that rule.

## A rule for new behavior

Write the service test first. Then put the rule in the service, the SQL in a
query, and the HTTP detail in the adapter. If a route starts to branch on a
business condition, move that branch into the service.

This rule keeps the web and API from drifting. It also makes the service test
the fastest test in the suite.

## Check yourself

Add a new service function and ask which layer needs to change. If the answer is
"the web route and the API route", the rule is in the wrong place. The service
should be the only new code.

Next: [a server that answers](/learn-py-web/part-3/a-server-that-answers/).
