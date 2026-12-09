---
title: HTML from Python
description: Build pages with htpy components, escape text, and serve Pico CSS.
---

We could write HTML in strings. Strings do not know which values are trusted,
and one missed escape becomes a cross-site scripting bug. htpy builds HTML from
Python values instead. Text children are escaped by default, attributes are
escaped, and the result is a real HTML document.

There are no template files. A page is a function that returns an `Element`.
Composition is a function call. That is the whole idea.

## New words

| Word | Meaning |
|---|---|
| component | a function that returns part of a page |
| element | one HTML tag with attributes and children |
| escaping | turning `<` into `&lt;` so text cannot become markup |
| doctype | the `<!doctype html>` line that tells the browser this is HTML5 |
| static file | a file served as-is, such as CSS |

## Add the dependency

```console
$ uv add htpy
```

## The layout

`src/todo_web/components/layout.py` wraps every page:

```python title="src/todo_web/components/layout.py"
def page(title: str, content: Node) -> Element:
    return html(lang="en")[
        head[
            meta(charset="utf-8"),
            meta(name="viewport", content="width=device-width, initial-scale=1"),
            title_tag[f"{title} · Todo"],
            link(rel="stylesheet", href="/static/pico.min.css"),
            link(rel="stylesheet", href="/static/a11y.css"),
        ],
        body[
            a(".skip-link", href="#main")["Skip to content"],
            header(".container")[nav(aria_label="Primary")[a(href="/")["Todo"]]],
            main("#main.container", tabindex="-1")[content],
            footer(".container")[p["A small todo app."]],
        ],
    ]
```

htpy adds `<!doctype html>` automatically when the root is `html`. The skip
link, header, main, and footer are siblings; the main landmark gets `id="main"`
so the skip link can focus it. Children go inside square brackets.

## The index page

`src/todo_web/components/todos.py` renders the list and the create form:

```python title="src/todo_web/components/todos.py"
def index_page(
    todos: list[Todo],
    current_filter: TodoFilter,
    active_count: int,
    error: str | None = None,
    draft: str = "",
) -> Element:
    return page(
        "Todos",
        [
            h1["Todos"],
            p[f"{active_count} active"],
            filter_nav(current_filter),
            error and p(role="alert")[error] or None,
            form(action="/todos", method="post")[
                label(for_="title")["New task"],
                input(type="text", id="title", name="title", value=draft, required=True),
                button(type="submit")["Add"],
            ],
            ul(aria_label="Tasks")[
                [_task_item(todo) for todo in todos] or li["Nothing here yet."],
            ],
        ],
    )
```

The form is plain HTML. There is no JavaScript. A `None` child renders nothing,
so the error paragraph appears only when there is an error. `for_` becomes the
`for` attribute because `for` is a Python keyword.

## Escaping

If a title contains `<script>`, the component escapes it:

```python
from htpy import p

print(p["<script>alert(1)</script>"])
```

The output is `<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>`. The browser shows the
text instead of running it. The end-to-end test checks this exact behavior.

## Static CSS

Download Pico CSS into the package:

```console
$ mkdir -p src/todo_web/static
$ curl -LsSf https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css \
    -o src/todo_web/static/pico.min.css
```

Add one accessibility rule for the skip link:

```css title="src/todo_web/static/a11y.css"
.skip-link { position: absolute; left: -9999px; }
.skip-link:focus {
    left: 1rem; top: 1rem; z-index: 10; padding: 0.5rem 0.75rem;
    border-radius: 0.35rem; background: #0f6b62; color: #eef7f4;
}
```

Flask serves both files at `/static/`. Pico is the whole design; `a11y.css`
adds only the hidden-until-focus skip link.

## The behavior

`GET /` returns `200` with the empty state, the form, and the CSS link. The
router test asserts those pieces:

```python title="tests/test_router.py"
def test_index_shows_empty_state_and_form(client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.text
    assert "Nothing here yet." in body
    assert 'action="/todos"' in body
    assert "/static/pico.min.css" in body
    assert "<!doctype html>" in body
```

Run the suite. The index route calls `index_page` with the rows from the store
and the active count.

## If something went wrong

**`TypeError: ... is not a valid child element`**: a component received a list
of mixed values or a value htpy does not know. Convert it to a string or an
element.

**The page shows `&lt;`**: the value is being escaped, which is correct. If you
need trusted markup, pass `Markup`; do not use it for user data.

**The CSS is missing**: the file is not under `src/todo_web/static/`, or the
link path is wrong. Flask's static route uses the package folder.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/components src/todo_web/static tests/test_router.py
$ git commit -m "Render the todo page"
```

Next, a form sends data and a redirect sends the browser to a new page.

Next: [forms and redirects](/learn-py-web/part-3/forms-and-redirects/).
