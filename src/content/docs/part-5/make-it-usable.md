---
title: Make it usable
description: Empty states, counts, filters, labels, and a page that works on a phone.
---

The app works. Now make it feel finished. This page is a manual usability pass;
the next page runs the suite. Usability is not a coat of paint on top; it is
part of the behavior. A list with no tasks should say so. A filter
should show which view is active. A form control should have a label. A phone
should not need a horizontal scroll.

## New words

| Word | Meaning |
|---|---|
| empty state | the message shown when there is no data |
| active state | the filter link that matches the current view |
| label | the text that names a form control |
| `aria-current` | the attribute that marks the current link |
| responsive | the layout adapts to a narrow screen |
| contrast | the difference between text and its background |

## The empty state

```python title="src/todo_web/components/todos.py"
ul(aria_label="Tasks")[
    [_task_item(todo) for todo in todos] or li["Nothing here yet."],
]
```

The `or` is a Python idiom: an empty list is false, so the right side renders.
The list always has a label, even when it has no items.

## Counts

The index route counts the active tasks:

```python title="src/todo_web/web.py"
def _active_count() -> int:
    return get_db().queries.count_todos(done=0)
```

The page shows `p[f"{active_count} active"]`. The count comes from SQL, not from
counting the rendered list, so it stays correct when a filter hides rows.

## Filters

The filter links mark the current view:

```python title="src/todo_web/components/layout.py"
def item(label: str, value: TodoFilter) -> Element:
    return a(
        href=f"/?filter={value.value}",
        aria_current="page" if current == value else None,
    )[label]
```

`aria-current="page"` is announced by screen readers. Pico CSS gives the link a
visual difference from its `aria-current` styling. No custom CSS is required.

## Labels and focus

Every input has a label tied to its id:

```python title="src/todo_web/components/todos.py"
label(for_="title")["New task"]
input(type="text", id="title", name="title", required=True, autofocus=True)
```

The `for_` becomes the HTML `for` attribute. The `id` and the `for` value match.
The browser focuses the first field on the page with `autofocus`, and the
keyboard can reach every button.

## A phone-width check

Pico is responsive by default, but a long title can still push a layout. Test at
390 by 844 pixels with JavaScript disabled. The title should wrap, the buttons
should stay visible, and the page should not scroll sideways.

Do this once with a fresh database:

1. Add three tasks, including one long title.
2. Toggle one, edit another, delete the third.
3. Follow each filter and check the counts.
4. Stop the server, start it, and confirm the tasks remain.
5. Repeat at phone width with JavaScript disabled.

If all five pass, the single-user app is usable.

## If something went wrong

**The count is wrong after a filter**: it counts all active rows instead of the
current user's rows, or it counts the rendered subset. Count in SQL with the
same condition as the list.

**A label does not focus the input**: the `for` value and the input `id` differ.

**The page scrolls sideways**: a long unbroken string or a fixed-width element
is wider than the viewport. Let the title wrap; do not add a custom width.

## Save this step

```console
$ git add src/todo_web/components src/todo_web/web.py tests
$ git commit -m "Make the todo list usable"
```

Next, measure before you make it faster.

Next: [make it fast enough](/learn-py-web/part-5/make-it-fast-enough/).
