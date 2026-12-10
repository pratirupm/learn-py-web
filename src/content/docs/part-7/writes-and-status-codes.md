---
title: Writes and status codes
description: Create, update, and delete over HTTP with bearer tokens and clear status codes.
---

Reads are safe. Writes need a scope, a contract, and a status code that matches
what happened.

## The status codes

| Code | Meaning in this API |
| --- | --- |
| 200 | a read or update succeeded |
| 201 | a task was created |
| 204 | a task was deleted |
| 401 | the token is missing or invalid |
| 403 | the token lacks the needed scope |
| 404 | the task is missing or not yours |
| 422 | the request body is invalid |

## Create

<!-- verify: src/todo_web/api/routes.py -->
```python title="src/todo_web/api/routes.py"
@router.post(
    "/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED, tags=["tasks"]
)
async def create_task(
    payload: TaskCreateIn,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TaskOut:
    principal.require("todos:write")
    task = await task_service.create_task(
        session,
        user_id=principal.user.id,
        title=payload.title,
        category=payload.category,
    )
    return TaskOut.model_validate(task)
```

`principal.require("todos:write")` raises 403 before the service runs. A read-only
token cannot create a task.

## Delete

<!-- verify: src/todo_web/api/routes.py -->
```python title="src/todo_web/api/routes.py"
@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["tasks"])
async def delete_task(
    task_id: int,
    principal: Annotated[ApiPrincipal, Depends(api_principal)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    principal.require("todos:write")
    await task_service.delete_task(
        session, user_id=principal.user.id, task_id=task_id
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

A 204 has no body. The task is gone, and the client does not need to parse JSON.

## Error shape

<!-- verify: src/todo_web/__init__.py -->
```python title="src/todo_web/__init__.py"
@app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> Response:
        status_code = 400
        code = "error"
        for kind, value in STATUS_FOR.items():
            if isinstance(exc, kind):
                status_code = value
                code = CODE_FOR[kind]
                break
        message = str(exc) or "Request failed."
        if _wants_json(request):
            body: dict[str, object] = {"error": {"code": code, "message": message}}
            if isinstance(exc, InvalidInput):
                body["error"] = {"code": code, "message": message, "fields": exc.errors}
            return JSONResponse(body, status_code=status_code)
        return HTMLResponse(
            str(error_page(status_code, message, _request_id(request), token=_csrf(request))),
            status_code=status_code,
        )
```

Every API error has the same envelope:

```json
{"error": {"code": "not_found", "message": "Task not found."}}
```

A client can branch on `code` without parsing a stack trace.

## The test

<!-- verify: tests/test_api_tasks.py -->
```python title="tests/test_api_tasks.py"
async def test_api_create_update_delete(api_client, db_session, user) -> None:
    response = await api_client.post(
        "/api/v1/tasks", json={"title": "  Buy milk  ", "category": "errand"}
    )
    assert response.status_code == 201
    task = response.json()
    assert task["title"] == "Buy milk"

    response = await api_client.patch(
        f"/api/v1/tasks/{task['id']}", json={"title": "Buy oat milk"}
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Buy oat milk"

    response = await api_client.delete(f"/api/v1/tasks/{task['id']}")
    assert response.status_code == 204
    assert (await api_client.get(f"/api/v1/tasks/{task['id']}")).status_code == 404
```

```console
$ uv run pytest tests/test_api_tasks.py -q
........                                                                 [100%]
```

## Save this step

```console
$ git add .
$ git commit -m "Add API writes and status codes"
```

Next, prove the two interfaces share one app.

## Why 422 instead of 400

A malformed JSON body is a 400 in many APIs. This app uses 422 for a body that
parsed but failed validation: a blank title, a bad category, a short password.
The client can show the field errors.

Pick a rule and keep it. The error envelope and the tests make the choice
visible.

## Check yourself

Send a valid JSON body with a blank title. The API returns 422 with a field
error. Send malformed JSON. FastAPI returns 422 as well, with a body error.
Neither request reaches the service.

Then send a valid title with a read-only token. The response is 403, before the
service. The order of checks is part of the contract.

The API returns the created or updated task, so a client does not need a second read. The delete returns no body because the resource is gone; the status code carries the result.

Keep the error envelope stable across versions. Clients build on it.

Next: [Two interfaces, one app](/learn-py-web/part-7/two-interfaces-one-app/).
