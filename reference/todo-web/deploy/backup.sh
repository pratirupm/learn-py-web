#!/usr/bin/env bash
set -euo pipefail

image="${TODO_IMAGE:-localhost/todo-web:latest}"
volume="${TODO_VOLUME:-todo-web_todo-data}"
dir="${1:-backups}"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$dir"

podman run --rm -i --user 0 \
	--volume "$volume":/data:ro \
	--volume "$(cd "$dir" && pwd)":/backup:Z \
	"$image" \
	python - "$stamp" <<'PY'
import sqlite3
import sys

source = sqlite3.connect("/data/todos.db")
target = sqlite3.connect(f"/backup/todos-{sys.argv[1]}.db")
source.backup(target)
target.close()
source.close()
print(f"wrote /backup/todos-{sys.argv[1]}.db")
PY
