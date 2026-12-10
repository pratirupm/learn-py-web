---
title: Values and functions
description: Types, f-strings, defaults, and the small functions the app builds on.
---

A function is a name for a small piece of work. Good functions have one job, a
clear name, and a test that says what they promise. In this page we write a
price formatter and learn how Python represents text, numbers, and missing
values.

## New words

| Word | Meaning |
|---|---|
| `int` | a whole number |
| `float` | a number with a decimal point |
| `str` | text |
| f-string | a string that inserts values inside `{}` |
| default argument | a value used when the caller omits an argument |
| return value | the result a function hands back |

## The behavior

`format_price` takes an integer number of cents and returns a price with a
dollar sign and two decimal places. It also takes a currency symbol with a
default.

Write the test first:

```python title="tests/test_values.py"
from first_python.values import format_price


def test_price_has_two_decimals() -> None:
    assert format_price(1234) == "$12.34"


def test_currency_symbol_can_change() -> None:
    assert format_price(500, symbol="€") == "€5.00"
```

Run it and watch the import fail. Then add the function:

```python title="src/first_python/values.py"
def format_price(cents: int, symbol: str = "$") -> str:
    dollars = cents / 100
    return f"{symbol}{dollars:.2f}"
```

`cents / 100` produces a float. The format spec `.2f` rounds to two decimal
places. `symbol: str = "$"` is a default argument; a caller can pass another
symbol, or leave it out.

Run the tests:

```console
$ uv run pytest tests/test_values.py
2 passed in 0.01s
```

## Why not use a float for money?

A binary float cannot represent every decimal fraction exactly. For a todo app
this does not matter. For a ledger it does. Python's `decimal.Decimal` stores
decimal digits and is the right tool when cents must stay exact.

```python
from decimal import Decimal

price = Decimal("12.34")
```

We keep integers for cents here, which avoids the problem entirely. The
`format_price` function turns cents into a display string only at the edge.

## Small functions, clear names

A function should be clear to call from a test. If a function needs a database, a
request, or a running server, it is harder to test. The app pushes those
dependencies to the edge and keeps the rules in small functions.

`clean_title` is a preview of the next such rule. In the scratch project, put it
in `src/first_python/domain.py`:

```python title="src/first_python/domain.py"
def clean_title(raw: str) -> str:
    title = raw.strip()

    if not title:
        raise ValueError("Task cannot be empty.")

    return title
```

This function has no database and no FastAPI. A test can call it with a string and
read the result. When the form arrives later, Pydantic calls the same function.

## Nothing is returned

A function without a `return` returns `None`. That is fine for a function that
only prints or writes. The app avoids side effects in the small rules, so almost
every function here returns a value.

## If something went wrong

**`TypeError: format_price() missing 1 required positional argument`**: the
call omitted `cents`. Pass the number of cents.

**`ValueError: Unknown format code 'f' for object of type 'str'`**: the value
inside the braces is text, not a number. Check the division.

**`NameError: name 'symbol' is not defined`**: the default argument is spelled
differently from the name used in the body.

## Save this step

```console
$ git add src/first_python/values.py tests/test_values.py
$ git commit -m "Format prices"
```

Next, collections group values so we can summarize a list.

Next: [collections](/learn-py-web/part-1/collections/).
