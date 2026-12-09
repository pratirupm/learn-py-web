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
ul(class_="list-unstyled", aria_label="Tasks")[
    [_task_item(todo) for todo in todos]
] if todos else _empty_state()
```

The conditional expression chooses between the list and a card. The card has a
short message and an “Add a task” link that focuses the composer when JavaScript
is available; without scripts the link jumps to the `#title` field. The list
always has a label, even when it has no items.

## Counts

The index route reads one aggregate row:

```python title="src/todo_web/web.py"
def _counts() -> tuple[int, int, int]:
    row = get_db().queries.todo_counts()
    return int(row["total"]), int(row["active"]), int(row["done"])
```

The page shows the active count and passes the tuple to the filter tabs. The
totals come from SQL, not from counting the rendered list, so they stay correct
when a filter hides rows. One row also keeps the index page within its query
budget.

## Filters

The filter links mark the current view:

```python title="src/todo_web/components/layout.py"
def item(label: str, value: TodoFilter, count: int) -> Element:
    active = current == value
    return a(
        class_="nav-link active" if active else "nav-link",
        href=f"/?filter={value.value}",
        aria_current="page" if active else None,
    )[label, span(class_="small text-body-secondary ms-1")[str(count)]]
```

`aria-current="page"` is announced by screen readers. Bootstrap’s
`nav-underline` styles the active link; the count sits beside the label. The
links are ordinary `GET` links, so filtering still works without JavaScript.

## Progressive enhancement

`theme-boot.js` adds a `js` class before the page paints. `app.js` uses that
class to show the theme toggle, the password reveal, and the request-id copy
button. Without JavaScript, those controls stay hidden rather than failing when
clicked. The create, edit, delete, filter, login, and signup actions remain
ordinary forms and links.

## Labels and focus

Every input has a label tied to its id:

```python title="src/todo_web/components/todos.py"
label(for_="title")["New task"]
input(type="text", id="title", name="title", required=True)
```

The `for_` becomes the HTML `for` attribute. The `id` and the `for` value match.
The page does not move focus on load, so the heading is read first; the keyboard
can reach every field and button.

## A phone-width check

Bootstrap’s grid and the local theme are responsive, but a long title can still
push a layout. Test at 390 by 844 pixels with JavaScript disabled. The title
should wrap, the icon buttons should stay visible at 44px, and the page should
not scroll sideways. The composer stacks the category and add button below the
input on a phone and becomes one row at `576px`.

The release page runs the final click-through with a fresh database. Do not
repeat the same checklist twice; use this page to change the markup, then run
the release pass once.

## If something went wrong

**The count is wrong after a filter**: it counts all active rows instead of the
current user's rows, or it counts the rendered subset. Count in SQL with the
same condition as the list.

**A label does not focus the input**: the `for` value and the input `id` differ.

**The page scrolls sideways**: a long unbroken string or a fixed-width element
is wider than the viewport. Let the title wrap; check the composer and the task
card at 390px before changing a width.

## Save this step

```console
$ git add src/todo_web/components src/todo_web/web.py tests
$ git commit -m "Make the todo list usable"
```

Next, measure before you make it faster.

Next: [make it fast enough](/learn-py-web/part-5/make-it-fast-enough/).
