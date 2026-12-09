---
title: Comprehensions, iterators, generators
description: Build collections in one expression and stream values with yield.
---

A loop is the clearest way to do many things. A comprehension is the clearest
way to build one collection from another. A generator is the clearest way to
produce values one at a time without building a list.

## New words

| Word | Meaning |
|---|---|
| comprehension | a one-expression loop that builds a collection |
| iterator | an object that returns values one at a time |
| generator | a function that yields values lazily |
| lazy | work happens when a value is requested |
| consume | read values from an iterator |

## List comprehensions

```python
numbers = [1, 2, 3, 4]
doubled = [number * 2 for number in numbers]
```

The expression before `for` is applied to each item. A condition can filter:

```python
even = [number for number in numbers if number % 2 == 0]
```

Keep comprehensions short. If the expression needs a second line of thought,
write a loop.

## Dictionary and set comprehensions

```python
lengths = {title: len(title) for title in ["milk", "bread"]}
unique = {title.lower() for title in ["Milk", "milk"]}
```

The first builds a dictionary, the second a set. The syntax is the same; the
brackets decide the result.

## The behavior

`active_titles` takes a list of todo dictionaries and yields the titles of the
ones that are not done. It should be lazy.

```python title="tests/test_iterators.py"
from first_python.iterators import active_titles


def test_active_titles_is_lazy() -> None:
    todos = [
        {"title": "a", "done": False},
        {"title": "b", "done": True},
        {"title": "c", "done": False},
    ]

    result = active_titles(todos)
    assert next(result) == "a"
    assert next(result) == "c"
```

Add the generator:

```python title="src/first_python/iterators.py"
from collections.abc import Iterable


def active_titles(todos: Iterable[dict[str, object]]) -> Iterable[str]:
    for todo in todos:
        if not todo["done"]:
            yield str(todo["title"])
```

`yield` turns the function into a generator. The body does not run until the
caller asks for a value. `next(result)` runs the loop until it reaches the first
matching title.

## Exhaustion

A generator can be consumed once. When it runs out, `next` raises
`StopIteration`. A `for` loop handles that for you.

```python
result = active_titles(todos)
list(result)  # ["a", "c"]
list(result)  # []
```

If you need to walk the values twice, make a list. That trades memory for the
ability to repeat the walk.

## Why lazy matters

Creating a generator is cheap; work starts on the first `next()` or iteration.
Memory grows in proportion to what the consumer asks for. The app uses lists for page-sized data; laziness matters
more for logs, files, and streams.

## If something went wrong

**`StopIteration`**: the generator is empty or already consumed. Check the
input and whether you converted it to a list earlier.

**`TypeError: 'generator' object is not subscriptable`**: a generator has no
index. Convert it to a list or use `next`.

**`RuntimeError: generator ignored GeneratorExit`**: a generator caught an exit
exception and yielded again. Let the exit propagate.

## Save this step

```console
$ git add src/first_python/iterators.py tests/test_iterators.py
$ git commit -m "Stream active titles"
```

Next, modules and packages keep the project from becoming one long file.

Next: [modules and packages](/learn-py-web/part-1/modules-and-packages/).
