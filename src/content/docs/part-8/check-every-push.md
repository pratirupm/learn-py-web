---
title: Check every push
description: Run the app tests, lint, type check, and coverage in GitHub Actions.
---

The same commands you run locally should run on every push. A fresh runner
catches a missing lockfile and a path that only works on your machine.

## New words

| Word | Meaning |
| --- | --- |
| runner | the machine GitHub starts for a job |
| job | one group of steps in a workflow |
| cache | saved data reused by a later run |
| artifact | a file a job leaves for people or another job |

## The workflow

<!-- verify: repo:.github/workflows/app-checks.yml -->
```yaml title=".github/workflows/app-checks.yml"
name: App checks

on:
  push:
    paths:
      - "reference/todo-web/**"
      - ".github/workflows/app-checks.yml"
  pull_request:
    paths:
      - "reference/todo-web/**"

permissions:
  contents: read

jobs:
  check:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: reference/todo-web
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
        with:
          version: "0.13.10"
      - name: Install Python
        run: uv python install 3.14
      - name: Sync
        run: uv sync --locked
      - name: Format
        run: uv run ruff format --check
      - name: Lint
        run: uv run ruff check
      - name: Type check
        run: uv run ty check
      - name: Tests
        run: uv run pytest --cov --cov-fail-under=90
```

The workflow uses the same `uv` version as the app. `--locked` fails if the
lockfile and `pyproject.toml` disagree. `--cov-fail-under=90` fails a drop in
coverage.

## Run it locally

```console
$ cd reference/todo-web
$ uv run ruff format --check
48 files already formatted
$ uv run ruff check
All checks passed!
$ uv run ty check
All checks passed!
$ uv run pytest --cov --cov-fail-under=90 -q
60 passed
Required test coverage of 90% reached. Total coverage: 91.16%
```

The workflow is the same list. If it passes here, the runner has a real chance.

## Why not only tests?

A test can pass while the code is unformatted, untyped, or missing a dependency.
The four checks catch different failures. They are cheap enough to run together.

## Save this step

```console
$ git add .github/workflows/app-checks.yml
$ git commit -m "Run app checks on every push"
```

Next, put the stack on a real Linux host.

## What a red check means

A red check is not a punishment. It is a message: the code on this branch does
not meet a rule the project already agreed on. Read the job log, run the same
command locally, and fix the cause.

If the check is flaky, fix the flake. Do not disable the job.

A path filter keeps the job from running on documentation-only changes. That is a convenience, not a security boundary. If the app code is touched, the check runs.

The workflow runs on pull requests and pushes. A pull request from a fork does not get repository secrets, which is why the check job needs none. The image and deploy jobs are separate and only run on the main branch or a tag.

A green check is not a deploy. It only says the code passed the tests and the checks.

Next: [Deploy to a Linux host](/learn-py-web/part-8/deploy-to-a-linux-host/).
