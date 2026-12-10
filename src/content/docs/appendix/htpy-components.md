---
title: htpy components
description: Elements, attributes, children, fragments, and escaping in Python.
---

htpy builds HTML from Python values. An element is called with attributes and
indexed with children. The result is an `Element`; `str(element)` is the HTML.

## Elements

```python
from htpy import body, h1, html, main, p

page = html[
    body[
        main(".container")[
            h1["Todos"],
            p["Nothing here yet."],
        ]
    ]
]
```

`html` adds `<!doctype html>`. `main(".container")` is shorthand for a class
attribute. Children go inside `[]`; a list renders each child in order.

## Attributes

```python
from htpy import a, form, input, label

a(href="/login")["Log in"]
form(action="/tasks", method="post")[
    label(for_="title")["Task"],
    input(type="text", id="title", name="title", required=True),
]
```

Python keywords get a trailing underscore: `for_` becomes `for`, `class_`
becomes `class`. Other underscores become hyphens, so `aria_current` becomes
`aria-current`.

## Escaping

Strings are escaped by default:

```python
from htpy import p

print(p["<script>alert(1)</script>"])
```

The output is `<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>`. Do not pass `Markup`
for user data. `Markup` is only for trusted HTML you generated yourself.

## Conditions and loops

`None` and `False` children render nothing. A list or generator renders its
items.

```python
error and p(role="alert")[error] or None
ul[[li[todo.title] for todo in todos] or li["Nothing here yet."]]
```

The second line uses Python's `or` to choose the empty state. It is a small
idiom, not a template language.

## Fragments

A fragment groups children without a wrapper element:

```python
from htpy import fragment, i

content = fragment["Hello ", i["world"]]
```

Fragments are useful when a component returns several siblings.

## Static files

```python
from htpy import link

link(rel="stylesheet", href="/static/bootstrap.min.css")
link(rel="stylesheet", href="/static/app.css")
```

The app serves the files from `src/todo_web/static/`. It uses Bootstrap 5.3
plus one local theme stylesheet; both are served from the package, not a CDN.

## Testing

Render the component and assert on the string:

```python
def test_empty_state() -> None:
    page = tasks_page([], TaskFilter.all, (0, 0, 0), user, "")
    assert "Nothing here yet." in str(page)
    assert "<!doctype html>" in str(page)
```

For escaping, assert the escaped form and assert the raw payload is absent.
Keep assertions on behavior and text, not on the whole document.

## Common mistakes

- Passing a list of mixed values where htpy expects a node.
- Using `class` instead of `class_`.
- Calling `str` on user data and forgetting that htpy would have escaped it.
- Adding `Markup` to a value that came from a form.

Next: [testing and debugging](/learn-py-web/appendix/testing-and-debugging/).
