---
title: Collections
description: Lists, tuples, dictionaries, and sets, and the summaries they make clear.
---

A collection holds several values. Python has four everyday collections:
lists, tuples, dictionaries, and sets. Each has a different promise about order,
duplicates, and change. This page uses them to summarize a todo list.

## New words

| Word | Meaning |
|---|---|
| list | an ordered, changeable collection |
| tuple | an ordered, unchangeable collection |
| dictionary | a mapping from keys to values |
| set | an unordered collection of unique values |
| method | a function attached to a value |

## Lists keep order

A list is written with square brackets. It can grow and change.

```python
titles = ["buy milk", "learn Python"]
titles.append("walk the dog")
```

`append` adds one value at the end. Indexing starts at zero: `titles[0]` is the
first title. A negative index counts from the end: `titles[-1]` is the last one.

## Tuples are fixed

A tuple is written with parentheses. It cannot be changed after it is created.

```python
point = (3, 4)
x, y = point
```

Tuples are useful when a function needs to return two related values. The
unpacking line gives each value a name.

## Dictionaries map keys to values

A dictionary stores a value under a key. Lookups are fast, and the key can be
text.

```python
counts = {"active": 2, "done": 1}
counts["active"] += 1
```

If the key is missing, `counts["missing"]` raises `KeyError`. Use `.get` when a
missing key is normal:

```python
counts.get("archived", 0)
```

The second argument is the fallback.

## Sets remove duplicates

A set is written with braces. It has no order and no duplicate values.

```python
tags = {"home", "work", "home"}
len(tags)  # 2
```

Sets are good for membership tests and for unique words. They are not good for
display order. Convert to a sorted list when order matters.

## The behavior

`summarize` takes a list of dictionaries and returns counts by status. Write
the test first:

```python title="tests/test_collections.py"
from first_python.collections import summarize


def test_summarize_counts_statuses() -> None:
    todos = [
        {"title": "a", "done": False},
        {"title": "b", "done": True},
        {"title": "c", "done": False},
    ]

    assert summarize(todos) == {"active": 2, "done": 1}
```

The test says the result is a dictionary with two keys. Add the function:

```python title="src/first_python/collections.py"
def summarize(todos: list[dict[str, object]]) -> dict[str, int]:
    counts = {"active": 0, "done": 0}

    for todo in todos:
        key = "done" if todo["done"] else "active"
        counts[key] += 1

    return counts
```

The loop chooses a key and increments the matching count. The type hint says the
input is a list of dictionaries and the result maps text to integers.

Run the tests. They pass. Add a test for an empty list and make sure the result
is `{"active": 0, "done": 0}`; the function already handles it because the
counts start at zero.

## If something went wrong

**`KeyError: 'done'`**: a dictionary in the list has no `done` key. Check the
input shape.

**`TypeError: list indices must be integers or slices, not str`**: you indexed a
list with a string. Use a dictionary for named fields.

**`AttributeError: 'list' object has no attribute 'items'`**: `.items()` belongs
to dictionaries, not lists. Loop over the list directly.

## Save this step

```console
$ git add src/first_python/collections.py tests/test_collections.py
$ git commit -m "Summarize todos"
```

Next, classes give the todo data a name and a shape.

Next: [classes and dataclasses](/learn-py-web/part-1/classes-and-dataclasses/).
