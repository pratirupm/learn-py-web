#!/usr/bin/env bash
set -euo pipefail

app="reference/todo-web"
image="localhost/todo-web:check"
volume="todo-backup-check-data"
dir="$(mktemp -d)"

cleanup() {
	podman volume rm -f "$volume" >/dev/null 2>&1 || true
	rm -rf "$dir"
}
trap cleanup EXIT

podman build --format docker -f "$app/deploy/Containerfile" -t "$image" "$app" >/dev/null
podman volume create "$volume" >/dev/null

podman run --rm \
	--volume "$volume":/data \
	--env APP_ENV=development \
	--env SECRET_KEY=backup-check-secret-at-least-32-bytes \
	--env BASE_URL=http://127.0.0.1:18082 \
	--env SECURE_COOKIES=false \
	"$image" alembic upgrade head >/dev/null

podman run --rm -i \
	--volume "$volume":/data \
	"$image" \
	python - <<'PY'
import sqlite3

conn = sqlite3.connect("/data/todos.db")
conn.execute(
    "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
    ("backup@example.com", "!disabled", 0),
)
conn.execute(
    "INSERT INTO tasks (user_id, title, category, done, created_at) VALUES (1, ?, '', 0, 0)",
    ("backup me",),
)
conn.commit()
conn.close()
PY

TODO_IMAGE="$image" TODO_VOLUME="$volume" bash "$app/deploy/backup.sh" "$dir" >/dev/null

backup="$(find "$dir" -name 'todos-*.db' | head -1)"
python3 - "$backup" <<'PY'
import sqlite3
import sys

conn = sqlite3.connect(sys.argv[1])
count = conn.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
conn.close()
assert count == 1, count
print("backup contains the task")
PY
