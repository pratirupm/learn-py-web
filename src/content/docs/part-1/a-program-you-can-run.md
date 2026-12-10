---
title: A program you can run
description: Create a uv project, write a failing test, and make it pass.
---

Every project starts with a command and a test. In this page we create a uv
project, add pytest, write one failing test, and add the smallest function that
makes it pass. That loop is the engine of the whole book.

You do not need to install Python separately. uv downloads and pins a Python
version for the project. The lockfile records every package, so another person
can reproduce the environment later.

## New words

| Word | Meaning |
|---|---|
| project | a folder with a `pyproject.toml` and a package |
| package | an importable folder of Python modules |
| dependency | another package your project uses |
| test | a function that states a fact and fails when it is false |
| pytest | the test runner used throughout the book |
| lockfile | a file that records exact dependency versions |
| `assert` | a statement that fails the test when its condition is false |

## Create the project

```console
$ uv init --package --vcs none --python 3.14 first-python
$ cd first-python
$ mkdir -p tests
$ uv add --dev pytest
```

`uv init --package --vcs none` creates a `src/first_python/` package, a
`pyproject.toml`, and a `.python-version`. `uv add` writes `uv.lock`. It does
not create a Git repository or a `.gitignore`, because we make both ourselves
after the first working state.
`mkdir -p tests` creates the test folder. `uv add --dev pytest` adds pytest to
the development dependency group. Development dependencies are tools you need
while building, not packages the app ships.

Look at the files:

```console
$ ls
README.md  pyproject.toml  src  tests  uv.lock
```

The package folder has an `__init__.py`. The `tests/` folder is where we put
tests; we created it with `mkdir`.

## Ignore generated files

`--vcs none` tells uv not to create a Git repository or a `.gitignore`. We want
the first commit to start from a clean state, so we write the ignore file now.

<!-- verify: .gitignore -->
```gitignore title=".gitignore"
.venv/
__pycache__/
*.pyc
*.db
*.db-wal
*.db-shm
.coverage
htmlcov/
.pytest_cache/
.ruff_cache/

.env
backups/
```

The virtual environment, bytecode, test caches, local databases, and `.env` are
ignored. The file is part of the first commit.

## The behavior

The function `greet` takes a name and returns a greeting. The first test says a
plain name is greeted by name.

Write the test in `tests/test_greeting.py`:

```python title="tests/test_greeting.py"
from first_python.greeting import greet


def test_greet_uses_the_name() -> None:
    assert greet("Ada") == "Hello, Ada!"
```

The test imports a module that does not exist yet. Run it:

```console
$ uv run pytest
...
ERROR tests/test_greeting.py
ModuleNotFoundError: No module named 'first_python.greeting'
```

A missing module is a useful failure. It tells us the next small step: create
`src/first_python/greeting.py` with a `greet` function.

## Make it pass

```python title="src/first_python/greeting.py"
def greet(name: str) -> str:
    return f"Hello, {name}!"
```

`def` starts a function. `name: str` is a type hint; it says the argument should
be text. The arrow says the function returns text. The `f` before the string
turns `{name}` into the value of `name`.

Run the test again:

```console
$ uv run pytest
.                                                                    [100%]
1 passed in 0.01s
```

The test passes. We wrote a behavior down, watched it fail, and changed the
smallest thing that made it true.

## A second behavior

What if the name is empty? The app should not greet an empty string. Add a test:

```python title="tests/test_greeting.py"
def test_empty_name_gets_a_fallback() -> None:
    assert greet("") == "Hello, stranger!"
```

Run the tests. The new one fails because the function returns `Hello, !`. Change
the function:

```python title="src/first_python/greeting.py"
def greet(name: str) -> str:
    if not name:
        return "Hello, stranger!"
    return f"Hello, {name}!"
```

`if not name` is true for an empty string. Run the suite again; both tests pass.

## If something went wrong

**`ModuleNotFoundError: No module named 'first_python.greeting'`**: the file is
missing, in the wrong folder, or the function name is spelled differently.

**`error: Failed to spawn: pytest`**: pytest is not installed in this project.
Run `uv add --dev pytest` from the project folder.

**`no tests ran`**: the file does not start with `test_`, or the test function
does not start with `test_`. pytest collects only those names.

## Save this step

```console
$ git init
$ git add .gitignore .python-version pyproject.toml uv.lock src tests
$ git commit -m "Add a greeting function"
```

Your commit id will differ. That is expected.

<details>
<summary>Why a lockfile?</summary>

`pyproject.toml` records the version ranges you asked for. `uv.lock` records the
exact versions that were installed. Commit both. The lockfile is how a second
machine gets the same packages, months later.

</details>

The first program runs and its tests pass. Next, values and functions give us
more to work with.

Next: [values and functions](/learn-py-web/part-1/values-and-functions/).
