#!/usr/bin/env bash
set -euo pipefail

image="${TODO_IMAGE:-localhost/todo-web:latest}"
volume="${TODO_VOLUME:-todo-web_todo-data}"
backup="${1:?pass a backup file, for example backups/todos-2026-01-01T000000Z.db}"
cd "$(dirname "$0")"

podman-compose -f compose.yaml stop app

podman run --rm -i --user 0 \
	--volume "$volume":/data \
	--volume "$(cd "$(dirname "$backup")" && pwd)/$(basename "$backup")":/backup.db:ro,Z \
	"$image" \
	python - <<'PY'
import pathlib
import shutil

target = pathlib.Path("/data/todos.db")
for suffix in ("-wal", "-shm"):
    pathlib.Path(str(target) + suffix).unlink(missing_ok=True)
shutil.copyfile("/backup.db", target)
print(f"restored {target}")
PY

podman-compose -f compose.yaml start app
