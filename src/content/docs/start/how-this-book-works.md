---
title: How this book works
description: The test loop, the Git loop, and how to read code, output, and errors.
---

The book has two kinds of steps. The First Python steps teach one language idea
with a small program and a test. The app steps add one behavior to the todo app
with a test. Most pages use the same loop.

We describe the behavior, write a test for it, and run the test. The test fails.
Then we write the smallest code that makes it pass, run the test again, clean up,
and commit.

That loop repeats until the app is done. A failing test is a clear next step,
which helps when the language and the web are both new.

## The loop in detail

1. **State the behavior.** One sentence, in plain words.
2. **Write the test.** The test says what the app should do, in code.
3. **Run it.** `uv run pytest` runs the suite.
4. **Read the failure.** The traceback points at a file, a line, and a value.
5. **Make it pass.** Write the smallest change that turns the failure into a
   pass.
6. **Clean up.** Rename, move, or simplify now that the behavior is protected.
7. **Save the step.** Commit the working state in Git.

Most steps start with a failing test. A few setup, review, and release pages
have no new behavior to test; they run the existing suite instead. That is the
exception, not the rule.

## The Git loop

Git appears from the first working state onward. You will see a short sequence
at the end of most steps:

```console
$ git status
$ git diff
$ git add src/todo_web/domain.py
$ git commit -m "Validate todo titles"
```

The commands are not decoration. `status` tells you what changed, `diff` shows
how, `add` chooses what goes into the snapshot, and `commit` saves it. We repeat
the sequence until it is automatic.

## Reading the code

Python cares about indentation. The book shows complete files and small
excerpts. A block with a file name above it belongs to that file:

```python title="src/todo_web/domain.py"
def clean_title(raw: str) -> str:
    title = raw.strip()

    if not title:
        raise ValueError("Task cannot be empty.")

    return title
```

The title bar tells you where the code lives. Sometimes a block shows only part
of a file. The prose says what was left out, and an ellipsis (`...`) marks the
gap. We never hide lines without telling you.

Terminal blocks start each command with `$`:

```console
$ uv run pytest
```

Type the part after `$`. The lines below it are output. Your paths, timings, and
commit hashes will differ from the book's. When that matters, the sentence after
the block says so.

## Reading errors

Python tracebacks read from the outside in. The last line names the exception.
The lines above it show the call stack, with the most recent call at the bottom.
The final `File` line points at the exact source line.

```console
$ uv run pytest
...
E   ValueError: Task cannot be empty.
```

A test failure is not the same as an import error. If the test ran and
asserted, the output shows the expected and actual values. That means the code
works but disagrees with the test. Fix the code or the expectation, not the
interpreter.

A Pydantic `ValidationError` is different again. It lists each bad field, the
input, and the reason. The route turns those details into a short message beside
the field.

## When you are stuck

Run the test again and read the first error, not the last. One mistake often
causes a pile of messages, and fixing the first can make the rest disappear.

Check that you are in the project folder. Check the spelling of names. Compare
your code with the block character by character. If a type or word is new, look
it up in the glossary at the back.

## What “Going deeper” is for

Some steps end with folded sections:

<details>
<summary>An example</summary>

This text is optional. It explains a piece of background that is interesting but
not required for the next step.

</details>

Read them if you are curious. Skip them if you want to keep building. The app
works either way.

Next: [Python for programmers](/learn-py-web/start/python-for-programmers/).
