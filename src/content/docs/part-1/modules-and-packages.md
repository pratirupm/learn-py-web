---
title: Modules and packages
description: Split code into files, import it by name, and keep the package layout honest.
---

A module is a Python file. A package is a folder of modules with an
`__init__.py`. The app grows from a handful of files to two packages, and a
clear layout keeps imports readable.

## New words

| Word | Meaning |
|---|---|
| module | one `.py` file |
| package | a folder with an `__init__.py` |
| import | make names from another module available |
| `src` layout | put the package under `src/` so tests import the installed code |
| entry point | the function a command runs |
| `__name__` | the module name; it is `"__main__"` when the file runs directly |

## The package

```text
first-python/
    pyproject.toml
    src/first_python/
        __init__.py
        values.py
        models.py
    tests/
```

`src/first_python/__init__.py` can be empty, or it can re-export a small public
surface. Start empty. Add exports when a caller needs them.

## Imports

```python
from first_python.values import format_price
from first_python.models import Todo
```

Import the names you use. Avoid `from first_python import *`; it hides where a
name came from and makes a checker's job harder.

Imports are absolute from the package name. A relative import such as
`from .values import format_price` works inside the package. The app uses
relative imports between its own modules, and tests use absolute imports from
the package name so they can run from the project root.

## The behavior

A command-line entry point prints a summary. Add a test that calls `main` with a
list of titles:

```python title="tests/test_cli.py"
from first_python.cli import main


def test_main_prints_a_count(capsys) -> None:
    main(["milk", "bread"])
    captured = capsys.readouterr()
    assert "2 tasks" in captured.out
```

`capsys` is a pytest fixture that captures printed output. The test drives the
same function the command uses.

Add the module:

```python title="src/first_python/cli.py"
def main(titles: list[str]) -> None:
    print(f"{len(titles)} tasks")
```

## `__main__`

A module can run with `python -m`. Add `src/first_python/__main__.py`:

```python title="src/first_python/__main__.py"
from .cli import main

if __name__ == "__main__":
    main(["milk", "bread"])
```

`python -m first_python` runs that file. The app uses the same pattern for the
waitress server: `python -m todo_web`.

## Circular imports

Two modules that import each other at the top of the file can fail. Move the
shared value to a third module, or import inside the function that needs it.
The app keeps `domain`, `models`, `db`, and `web` in one direction:

```text
web -> db -> models -> domain
```

No arrow points back. That makes the import graph clear to read.

## If something went wrong

**`ModuleNotFoundError: No module named 'first_python'`**: run commands from the
project root, or check the package folder name.

**`ImportError: cannot import name 'X'`**: the name is spelled differently or
lives in another module.

**`ImportError: attempted relative import with no known parent package`**: run
the file with `python -m package.module`, not `python path/to/file.py`.

## Save this step

```console
$ git add src/first_python/__main__.py src/first_python/cli.py tests/test_cli.py
$ git commit -m "Add a command entry point"
```

Next, decorators and context managers wrap behavior cleanly.

Next: [decorators and context managers](/learn-py-web/part-1/decorators-and-context-managers/).
