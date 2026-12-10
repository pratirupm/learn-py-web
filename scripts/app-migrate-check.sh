#!/usr/bin/env bash
set -euo pipefail

cd reference/todo-web
uv run pytest tests/test_migrations.py -q
