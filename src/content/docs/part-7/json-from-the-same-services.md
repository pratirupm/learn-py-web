---
title: JSON from the same services
description: Expose the task list as JSON, with response models and OpenAPI.
---

The API is not a second app. It is a second adapter over the same services the
web pages use.

## New words

| Word | Meaning |
| --- | --- |
| JSON | a text format for structured data |
| response model | the Pydantic shape the API promises |
| OpenAPI | a machine-readable description of the API |
| versioned API | a URL prefix such as `/api/v1` that can change separately |

## The API contract

<!-- verify: src/todo_web/api/schemas.py -->
```python title="src/todo_web/api/schemas.py"
class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    done: bool
    created_at: int


class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = ""
```

The output model does not include `user_id`. The caller already knows who they
are; the owner is not part of the response.

## The read route

<!-- verify: src/todo_web/api/routes.py -->
```python title="src/todo_web/api/routes.py"
@router.get("/tasks", response_model=list[TaskOut], tags=["tasks"])
async def list_tasks(
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> list[TaskOut]:
    principal.require("todos:read")
    tasks = await task_service.list_tasks(session, user_id=principal.user.id)
    return [TaskOut.model_validate(task) for task in tasks]
```

`list_tasks` is the same service function the MPA calls. The only difference is
the response: `TaskOut` objects instead of htpy elements.

## OpenAPI

FastAPI generates a schema from the routes and models:

```console
$ curl -fsS http://127.0.0.1:8000/api/openapi.json | head -c 120
{"openapi":"3.1.0","info":{"title":"Todo API","version":"1.0.0"}...
```

The interactive docs are at `/api/docs`. In production, decide whether to expose
them or protect them. The app keeps them on by default for teaching.

## The test

<!-- verify: tests/test_api_tasks.py -->
```python title="tests/test_api_tasks.py"
async def test_api_lists_tasks(api_client, db_session, user) -> None:
    task = await service.create_task(db_session, user_id=user.id, title="Buy milk")
    response = await api_client.get("/api/v1/tasks")
    assert response.status_code == 200
    assert response.json() == [
        {
            "id": task.id,
            "title": "Buy milk",
            "category": "",
            "done": False,
            "created_at": task.created_at,
        }
    ]
```

The test checks the exact JSON body. A field rename is a contract change and
should fail a test.

```console
$ uv run pytest tests/test_api_tasks.py -q
........                                                                 [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Add the read-only JSON API"
```

Next, writes and status codes complete the API.

## Why version the API

A URL such as `/api/v1/tasks` gives you room to change the response later. The
web page and the API can move at different speeds. Add `/api/v2` when a change
cannot be made compatible.

The version is a promise to clients. It is not a decoration.

## Check yourself

Change a field name in `TaskOut` and run the API tests. The response contract
fails. Decide whether the change is a new API version or a coordinated update.
The test is doing its job.

The web tests should still pass, because the web adapter does not use the JSON
shape.

The API uses the same `Task` models internally. The response model is the boundary; a change to the response shape is a deliberate change to the contract, not an accident of the database row.

Next: [Writes and status codes](/learn-py-web/part-7/writes-and-status-codes/).
