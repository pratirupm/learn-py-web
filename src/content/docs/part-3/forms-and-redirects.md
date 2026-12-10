---
title: Forms and redirects
description: Accept a form, validate it, and redirect after a successful write.
---

A browser form is a POST request. The server validates it, calls a service, and
redirects so a refresh does not submit the form twice.

## New words

| Word | Meaning |
| --- | --- |
| POST | the HTTP method for creating or changing data |
| 303 See Other | a redirect that tells the browser to follow with GET |
| validation error | input the app refuses, with a message for the field |
| CSRF token | a value that proves the form came from this site |

## The route

<!-- verify: src/todo_web/web/routes.py -->
```python title="src/todo_web/web/routes.py"
@router.post("/tasks", response_class=HTMLResponse)
async def create_task(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form()] = "",
    category: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    try:
        await task_service.create_task(session, user_id=user.id, title=title, category=category)
    except InvalidInput as exc:
        current = TaskFilter.all
        tasks = await task_service.list_tasks(session, user_id=user.id)
        counts = await task_service.task_counts(session, user_id=user.id)
        return _html(
            task_pages.tasks_page(
                tasks,
                current,
                counts,
                user,
                request.state.csrf_token,
                error=exc.errors.get("title") or exc.errors.get("category"),
                draft=title,
                category=category,
            ),
            422,
        )
    return RedirectResponse("/tasks", status_code=303)
```

The route does four things: check CSRF, call the service, re-render on a
validation error, and redirect on success. It does not write SQL.

## Why 303

A successful POST returns `303 See Other` with `Location: /tasks`. The browser
follows with a GET. Refreshing the result page repeats the GET, not the POST.
That is the Post/Redirect/Get pattern.

## The test

<!-- verify: tests/test_web_tasks.py -->
```python title="tests/test_web_tasks.py"
async def test_create_task(auth_client, db_session, user) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tasks",
        data={"title": "  Buy milk  ", "category": "errand", "csrf_token": token},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/tasks"
    tasks = await service.list_tasks(db_session, user_id=user.id)
    assert [task.title for task in tasks] == ["Buy milk"]
```

The database assertion is the important one. A redirect alone does not prove
the task was stored.

## The failure path

<!-- verify: tests/test_web_tasks.py -->
```python title="tests/test_web_tasks.py"
async def test_create_task_shows_validation_error(auth_client, db_session, user) -> None:
    page = await auth_client.get("/tasks")
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tasks", data={"title": "   ", "csrf_token": token}
    )
    assert response.status_code == 422
    assert "Task cannot be empty." in response.text
```

A validation error returns `422` and the same page with the message. The browser
keeps the draft, so the person can fix it.

## Save this step

```console
$ git add .
$ git commit -m "Create tasks from a form"
```

Next, expected failures become clean HTML errors.

## Validation belongs in the service

The route parses the form, but the service decides what a valid title is. That
means the API gets the same rule without copying the route code. A blank title
is rejected in one place.

The route turns the service error into a form message or a JSON error. The
service does not know which one happened.

## Check yourself

Submit the same form twice with the same CSRF token. The first request creates a
task and redirects. The second request is a new POST; it creates a second task
unless the browser followed the redirect with GET. That is why the status is 303,
not 200.

Next: [Errors become responses](/learn-py-web/part-3/errors-become-responses/).
