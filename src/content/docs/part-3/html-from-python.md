---
title: HTML from Python
description: Build the page shell with htpy, serve static files, and render tasks.
---

The browser still receives HTML. We build that HTML with Python functions,
which means the same types and tests cover the page.

## New words

| Word | Meaning |
| --- | --- |
| component | a Python function that returns an HTML element |
| element | an htpy object such as `div(...)` or `h1[...]` |
| attribute | a name-value pair on an element, such as `class="card"` |
| escaping | turning `<` into `&lt;` so text cannot become code |

## The page shell

<!-- no-verify: simplified page shell -->
```python title="src/todo_web/web/components/layout.py"
def page(
    title: str,
    content: Node,
    *,
    user: User | None = None,
    token: str = "",
    shell: str = "auth",
) -> Element:
    return html(lang="en", data_bs_theme="light")[
        head[
            meta(charset="utf-8"),
            meta(name="viewport", content="width=device-width, initial-scale=1"),
            meta(name="color-scheme", content="light dark"),
            ...
            title_tag[f"{title} · Todo"],
            link(rel="stylesheet", href="/static/bootstrap.min.css"),
            link(rel="stylesheet", href="/static/app.css"),
            script(src="/static/theme-boot.js"),
        ],
        body[
            sprite(),
            div(class_=SHELLS[shell])[
                _skip_link(),
                header(class_="app-header")[
                    a(class_="fs-5 fw-semibold", href="/")["Todo"],
                    _account_nav(user, token),
                ],
                main("#main", tabindex="-1")[content],
            ],
            script(src="/static/app.js", defer=True),
        ],
    ]
```

`data_bs_theme` becomes `data-bs-theme`. `for_` becomes `for`, because `for` is
a Python keyword. The `main` element has an id so the skip link can focus it.

## The task page

<!-- no-verify: simplified page for this step -->
```python title="src/todo_web/web/components/tasks.py"
def tasks_page(
    tasks: list[Task],
    current_filter: TaskFilter,
    counts: tuple[int, int, int],
    user: User,
    token: str,
    error: str | None = None,
    draft: str = "",
    category: str = "",
) -> Element:
    total, active_count, _done_count = counts

    return page(
        "Tasks",
        [
            h1(class_="h3 fw-semibold mb-3")["Tasks"],
            p(class_="small text-body-secondary mb-3")[f"{active_count} active"],
            filter_nav(current_filter, counts),
            div(class_="alert alert-danger", role="alert")[error] if error else None,
            form(class_="mb-3", action="/tasks", method="post")[
                csrf_input(token),
                label(class_="visually-hidden", for_="title")["New task"],
                input(
                    class_="form-control flex-grow-1",
                    type="text",
                    id="title",
                    name="title",
                    value=draft,
                    required=True,
                    maxlength="200",
                ),
                button(class_="btn btn-primary", type="submit")["Add task"],
            ],
            ul(class_="list-unstyled", aria_label="Tasks")[
                [_task_item(task, token) for task in tasks]
            ] if tasks else _empty_state(),
        ],
        user=user,
        token=token,
        shell="wide",
    )
```

The function is boring on purpose. It receives data and returns elements. It
does not query the database.

## Escaping

```python
from htpy import p

print(p["<script>alert(1)</script>"])
```

The output is `<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>`. The browser shows
the text instead of running it. The app never builds HTML with string
concatenation.

## Static files

The app serves Bootstrap, the local theme, the fonts, and the two small scripts
from `src/todo_web/static/`. The CSS is local so the production Content
Security Policy can stay strict.

## The test

<!-- verify: tests/test_web_tasks.py -->
```python title="tests/test_web_tasks.py"
async def test_tasks_page_lists_tasks(auth_client, db_session, user) -> None:
    await service.create_task(db_session, user_id=user.id, title="Buy milk")
    response = await auth_client.get("/tasks")
    assert response.status_code == 200
    assert "Buy milk" in response.text
    assert "1 active" in response.text
```

```console
$ uv run pytest tests/test_web_tasks.py -q
..........                                                               [100%]
```

The `auth_client` fixture logs the user in and keeps the session cookie. Part 5
builds the login page; the harness lets the page be tested now.

## Save this step

```console
$ git add .
$ git commit -m "Render the task page with htpy"
```

Next, forms turn a browser submission into a service call.

## Why components instead of templates

A template language adds a second syntax to learn and a second place for errors.
A component is a Python function. Your editor can jump to it, your type checker
can see it, and a test can call it without a browser.

The browser still gets plain HTML. View source on the page and you will see the
same elements a template would produce.

## Check yourself

Print a component with a `<script>` in its text and inspect the output. The
angle brackets are escaped. If they are not, the component is using a raw HTML
escape hatch that needs a security review.

Next: [Forms and redirects](/learn-py-web/part-3/forms-and-redirects/).
