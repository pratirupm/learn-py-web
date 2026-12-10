---
title: Set up your workbench
description: Install uv, check the tools, and make a folder for the project.
---

You need uv, Git, curl, a browser, and an editor. uv installs Python and every
Python package the book uses. You do not need to install Python separately,
create a virtual environment by hand, or use pip.

## Install uv

Use the installer from Astral:

```console
$ curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close the terminal and open a new one so the `uv` command is on your path. On
Windows, use the PowerShell installer from the uv documentation, then work
inside WSL 2. The commands in this book assume a Unix shell; WSL gives you one
without changing the rest of the instructions.

## Check the tools

```console
$ uv --version
uv 0.13.10
$ git --version
git version 2.56.1
$ curl --version
curl 8.18.0
```

The exact versions can differ. You need a working command for each. If `uv` is
missing, the installer did not update your shell path; open a new terminal and
try again.

## Make a folder

Create one folder for the book's work. The name is yours; the book uses
`python-web`.

```console
$ mkdir python-web
$ cd python-web
```

Inside it, the first step creates a uv project named `first-python`. Later,
Part 2 creates `todo-web` next to it. The book refers to those project folders
for the rest of the way.

## Git

Check that Git knows who you are:

```console
$ git config --global user.name
```

If that prints nothing, set a name and an email:

```console
$ git config --global user.name "Your Name"
$ git config --global user.email "you@example.com"
```

These appear in commits. Use whatever name and address you want; they do not
need to match a hosting account.

## An editor

Use any editor with Python support. VS Code with the Python extension, Zed, or
Neovim with a language server all work. The book shows file names and code, not
editor buttons.

## A browser

Any current browser will do. You will open `http://127.0.0.1:3000` and click
around. Keep the developer tools nearby; the Network tab shows the redirects the
book talks about. The app works with JavaScript disabled.

## The first command

In the next page you create a project and run a test:

```console
$ uv init --package --vcs none --python 3.14 first-python
$ cd first-python
$ mkdir -p tests
$ uv add --dev pytest
$ uv run pytest
```

`uv init` creates the folder and the package. `--vcs none` skips the Git
repository and the generated `.gitignore`; the next page writes the ignore file
before the first commit. `uv add` records a dependency and writes the lockfile.
`uv run` runs a command inside the project's environment. You never activate a
virtual environment by hand.

Next: [write the first failing test](/learn-py-web/part-1/a-program-you-can-run/).
