---
title: HTML from Python
description: Build pages with htpy components, escape text, and serve a local Bootstrap theme.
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
def page(title: str, content: Node, *, shell: str = "wide") -> Element:
    return html(lang="en", data_bs_theme="light")[
        head[
            meta(charset="utf-8"),
            meta(name="viewport", content="width=device-width, initial-scale=1"),
            meta(name="color-scheme", content="light dark"),
            title_tag[f"{title} · Todo"],
            link(rel="icon", href="/static/favicon.svg", type="image/svg+xml"),
            link(rel="stylesheet", href="/static/bootstrap.min.css"),
            link(rel="stylesheet", href="/static/app.css"),
            script(src="/static/theme-boot.js"),
        ],
        body[
            sprite(),
            div(class_=SHELLS[shell])[
                a(class_="visually-hidden-focusable", href="#main")[
                    "Skip to content"
                ],
                header(class_="app-header")[
                    a(href="/")["Todo"],
                    nav(aria_label="Account")[theme_toggle()],
                ],
                main("#main", tabindex="-1")[content],
            ],
            script(src="/static/app.js", defer=True),
        ],
    ]
```

htpy adds `<!doctype html>` automatically when the root is `html`. The skip
link, header, and main are siblings; the main landmark gets `id="main"` so the
skip link can focus it. Children go inside square brackets. `data_bs_theme`
becomes `data-bs-theme`; the same rule turns `aria_label` into `aria-label`.
The hidden sprite defines every icon path once; each task then uses a small
`<use>` reference, so a long list does not repeat the paths.

The shell selects a wide list, a narrow form, or an auth column. The header
carries the theme control. The two scripts are local files: one applies the
saved theme before paint, the other adds the small interactions.

## The index page

`src/todo_web/components/todos.py` renders the list and the create form:

```python title="src/todo_web/components/todos.py"
def index_page(
    todos: list[Todo],
    current_filter: TodoFilter,
    counts: tuple[int, int, int],
    error: str | None = None,
    draft: str = "",
    category: str = "",
) -> Element:
    total, active_count, done_count = counts

    return page(
        "Todos",
        [
            h1(class_="h3 fw-semibold mb-3")["Todos"],
            p(class_="small text-body-secondary mb-3")[f"{active_count} active"],
            filter_nav(current_filter, counts),
            div(class_="alert alert-danger", role="alert")[error] if error else None,
            form(class_="mb-3", action="/todos", method="post")[
                input(class_="form-control", type="text", id="title", name="title"),
                select(class_="form-select", id="new-category", name="category")[
                    option(value="", selected=not category)["No category"],
                    option(value="work", selected=category == "work")["Work"],
                    option(value="personal", selected=category == "personal")[
                        "Personal"
                    ],
                    option(value="errand", selected=category == "errand")["Errand"],
                    option(value="learn", selected=category == "learn")["Learn"],
                ],
                button(class_="btn btn-primary", type="submit")["Add task"],
            ],
            ul(class_="list-unstyled", aria_label="Tasks")[
                [_task_item(todo) for todo in todos]
            ] if todos else _empty_state(),
        ],
    )
```

The form is plain HTML. A `None` child renders nothing, so the error alert
appears only when there is an error. `for_` becomes the `for` attribute because
`for` is a Python keyword. `counts` comes from one aggregate SQL row, so the
three tabs show totals without three extra queries.

JavaScript is optional. The theme button, password reveal, and request-id copy
are hidden when scripts do not run; the create form and filter links still
submit normally.

## Escaping

If a title contains `<script>`, the component escapes it:

```python
from htpy import p

print(p["<script>alert(1)</script>"])
```

The output is `<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>`. The browser shows the
text instead of running it. The end-to-end test checks this exact behavior.

## Static CSS and scripts

The app uses Bootstrap 5.3 plus one local theme file. Both are served from the
package, not a CDN. Download Bootstrap:

```console
$ mkdir -p src/todo_web/static/fonts
$ curl -LsSf https://cdn.jsdelivr.net/npm/bootstrap@5.3.8/dist/css/bootstrap.min.css \
    -o src/todo_web/static/bootstrap.min.css
```

The rest is project design, not lesson code: `app.css`, `app.js`,
`theme-boot.js`, the favicon, and the Inter font. Copy the `static/` folder from
`reference/todo-web` in the book repository. `app.css` holds the zinc palette,
light and dark tokens, the 26rem auth column, and the 42rem app column. The two
scripts are small and local.

Flask serves every file at `/static/`. Keeping them local means the app needs no
third-party origin at runtime, and the strict CSP in Part 7 can stay
`script-src 'self'; style-src 'self'; font-src 'self'`.

The theme boot script is in the head so it can set the saved theme before the
first paint. It is an external file, not an inline script, because the CSP
blocks inline script.

## The behavior

`GET /` returns `200` with the empty state, the form, and the stylesheet link.
The router test asserts those pieces:

```python title="tests/test_router.py"
def test_index_shows_empty_state_and_form(client) -> None:
    response = client.get("/")

    assert response.status_code == 200
    body = response.text
    assert "Nothing here yet." in body
    assert 'action="/todos"' in body
    assert "/static/bootstrap.min.css" in body
    assert "<!doctype html>" in body
```

Run the suite. The index route calls `index_page` with the rows from the store
and one aggregate count row.

## If something went wrong

**`TypeError: ... is not a valid child element`**: a component received a list
of mixed values or a value htpy does not know. Convert it to a string or an
element.

**The page shows `&lt;`**: the value is being escaped, which is correct. If you
need trusted markup, pass `Markup`; do not use it for user data.

**The CSS is missing**: the file is not under `src/todo_web/static/`, or the
link path is wrong. Flask's static route uses the package folder.

**The theme flashes light then dark**: the theme boot script is missing or
deferred. It must load in the head before the body renders.

## Save this step

```console
$ git add pyproject.toml uv.lock src/todo_web/components src/todo_web/static tests/test_router.py
$ git commit -m "Render the todo page"
```

Next, a form sends data and a redirect sends the browser to a new page.

Next: [forms and redirects](/learn-py-web/part-3/forms-and-redirects/).
