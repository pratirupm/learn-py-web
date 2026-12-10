---
title: Testing and debugging
description: Test services, HTML, JSON, migrations, and the running app without guessing.
---

The suite has layers because the app has layers. A failure should tell you which
layer broke.

## The layers

| Layer | Question | Example |
|---|---|---|
| service | is the rule correct? | `list_tasks` filters and enforces the owner |
| web | is the HTML and redirect correct? | `POST /tasks` returns 303 |
| API | is the JSON and status correct? | `POST /api/v1/tasks` returns 201 |
| migration | does old data survive? | `0002` backfills `user_id` |
| security | is the control present? | a forged CSRF token returns 403 |
| cross-interface | do both adapters share state? | create in web, read in API |

## The fixtures

- `migrated_template`: a session-scoped database with every migration applied.
- `db_path`: a copy of the template for one test.
- `app`: the FastAPI app with test settings and a fake mailer.
- `client`: `httpx.AsyncClient` with `ASGITransport`.
- `user`: one signed-up account.
- `auth_client`: a client with a session cookie.
- `api_client`: a client with a bearer token for the same user.

The template is copied, not shared. Tests cannot see each other's rows.

## An async test

```python
async def test_create_task(auth_client, db_session, user) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tasks", data={"title": "Buy milk", "csrf_token": token}
    )
    assert response.status_code == 303
```

`asyncio_mode = "auto"` means no decorator. The `client` keeps cookies, so the
session behaves like a browser.

## Debugging a failure

1. Run the narrowest test: `uv run pytest tests/test_api_tasks.py::test_api_lists_tasks -q`.
2. Add `-s` to see prints.
3. Use `--pdb` to drop into the failure.
4. Read the request id in a 500 response, then find the same id in the log.
5. If the database is the suspect, query the copied test database directly.

## A 500

The error page shows a request id. The log line has the same id and the
traceback. Do not copy a secret into a test or a log while debugging.

Next: [PostgreSQL](/learn-py-web/appendix/postgresql/).
