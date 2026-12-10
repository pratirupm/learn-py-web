---
title: Two interfaces, one app
description: Prove that a task created in the MPA appears in the API and the reverse.
---

The architecture is only real if a test proves it. The cross-interface tests
create a task in one adapter and read it through the other.

## New words

| Word | Meaning |
| --- | --- |
| adapter | a layer that translates between HTTP and the service |
| contract test | a test that checks a published response shape |
| cross-interface test | a test that writes through one interface and reads through the other |

## Web to API

<!-- verify: tests/test_cross_interface.py -->
```python title="tests/test_cross_interface.py"
async def test_web_creation_is_visible_to_api(auth_client, api_client, db_session) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tasks", data={"title": "from the web", "csrf_token": token}
    )
    assert response.status_code == 303
    response = await api_client.get("/api/v1/tasks")
    assert response.status_code == 200
    assert [task["title"] for task in response.json()] == ["from the web"]
```

## API to web

<!-- verify: tests/test_cross_interface.py -->
```python title="tests/test_cross_interface.py"
async def test_api_creation_is_visible_to_web(auth_client, api_client, db_session) -> None:
    response = await api_client.post("/api/v1/tasks", json={"title": "from the api"})
    assert response.status_code == 201
    page = await auth_client.get("/tasks")
    assert "from the api" in page.text
```

Both tests use the same `user` fixture. The web client has a session cookie; the
API client has a bearer token. Both reach the same `tasks` table through the
same service.

## The run

```console
$ uv run pytest tests/test_cross_interface.py -q
..                                                                       [100%]
```

If someone duplicates the filter logic in the API route, the first test still
passes but the service tests and the second test expose the drift.

## What you have

- One app.
- One migration history.
- A server-rendered MPA.
- A bearer-token JSON API.
- A shared service layer.
- Ownership in the queries.
- Tests at the service, web, API, migration, and security layers.

The app is complete. Next, run it for real.

## The cost of two interfaces

Two interfaces mean two sets of status codes, error shapes, and authentication
rules. The service layer keeps the business rules single, but the adapters still
need tests.

The cross-interface tests are the cheapest way to catch a duplicate rule. They
prove that both doors lead to the same room.

## Check yourself

Create a task in the web UI, then read it with the API. Create a second task in
the API, then read it in the web UI. Both work because there is one table and one
service.

If either direction fails, check the adapter before the service. The service
test should already prove the rule.

The tests use the same user and the same database. That is the point: the two clients are different, but the state is not. A real API client and a browser can work side by side.

Next: [Production logs](/learn-py-web/part-8/production-logs/).
