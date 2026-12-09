---
title: Forms and redirects
description: Validate form data with Pydantic, re-render with 422, and redirect with 303.
---

A form submission is a request with a body. The browser sends the fields, the
server validates them, and one of two things happens. A valid submission changes
the data and redirects. An invalid submission re-renders the form with the error
and the text the person typed.

That pattern is called post/redirect/get. It keeps the browser's refresh button
from repeating the change.

## New words

| Word | Meaning |
|---|---|
| form data | the fields from a submitted form |
| validation | checking that a value follows the rules |
| `422` | the request was understood, but a value is wrong |
| `303` | the change worked; read another URL |
| redirect | a response that tells the browser where to go next |
| draft | the text kept in the form after an error |

## The form model

`src/todo_web/forms.py` defines the shape of the create form:

<!-- no-verify: docstring omitted -->
```python title="src/todo_web/forms.py"
from typing import Literal


class TodoForm(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str
    category: Literal["", "work", "personal", "errand", "learn"] = ""

    @field_validator("title")
    @classmethod
    def title_must_be_clean(cls, value: str) -> str:
        return clean_title(value)
```

`extra="ignore"` lets the form carry the submit button's name or other hidden
fields. The validator calls the same `clean_title` function from Part 2, so the
rule has one home. The category is optional; the `Literal` keeps the server from
accepting a value the select never offers.

## The behavior

A valid `POST /todos` creates a row and returns `303` to `/`. An invalid one
returns `422` with the error text and the draft.

Write the tests:

```python title="tests/test_router.py"
def test_create_redirects_then_lists_task(client) -> None:
    response = client.post("/todos", data={"title": "learn python"})

    assert response.status_code == 303
    assert response.headers["Location"] == "/"
    assert "learn python" in client.get("/").text


def test_invalid_titles_are_rejected_with_422(client) -> None:
    response = client.post("/todos", data={"title": "   "})

    assert response.status_code == 422
    assert "Task cannot be empty." in response.text
```

The first test follows the redirect with a second request. The second checks the
status and the message.

## The route

```python title="src/todo_web/web.py"
@bp.post("/todos")
def create() -> ResponseReturnValue:
    try:
        form = TodoForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        query, _ = _filter()
        current_filter = query.filter if query else TodoFilter.all
        current_done = query.done if query else None
        return (
            str(
                index_page(
                    _todos(current_done),
                    current_filter,
                    _counts(),
                    error=first_error(exc),
                    draft=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                )
            ),
            422,
        )

    get_db().queries.create_todo(
        title=form.title,
        category=form.category,
        created_at=int(time.time()),
    )
    return redirect(url_for("web.index"), code=303)
```

`model_validate` turns the form dictionary into a `TodoForm`. A `ValidationError`
is caught at the boundary; the handler does not see it. `first_error` picks the
title message. The current filter is read again, so an invalid create on the
Active view re-renders the Active view. `url_for` builds the URL from the route
name, so a path change does not break the redirect.

## Keeping the draft

The invalid branch passes `draft=request.form.get("title", "")`. The component
puts it back into the input's `value` attribute. The person does not lose their
text when the rule rejects it.

## A query model

The filter comes from the query string, not a form. `TodoQuery` validates it:

<!-- no-verify: docstring omitted -->
```python title="src/todo_web/forms.py"
class TodoQuery(BaseModel):
    model_config = ConfigDict(extra="ignore")

    filter: TodoFilter = TodoFilter.all
```

An unknown filter raises a validation error, and the route returns `400`. The
same pattern handles any query string value that must be one of a small set.

## If something went wrong

**The form body is not parsed**: the form used JSON or another content type.
Send a normal HTML form with `application/x-www-form-urlencoded`; a JSON body
reaches validation with missing fields and returns `422`.

**`400` instead of `422`**: the request never reached validation. Check the
route and the filter.

**The page loses the draft**: the invalid branch is not passing
`request.form.get("title", "")`.

**A refresh repeats the create**: the success path returned `200` instead of
`303`. Use a redirect after every successful change.

## Save this step

```console
$ git add src/todo_web/forms.py src/todo_web/web.py src/todo_web/components tests/test_router.py
$ git commit -m "Create todos from a form"
```

Next, expected failures become clean responses instead of tracebacks.

Next: [errors become responses](/learn-py-web/part-3/errors-become-responses/).
