#!/usr/bin/env bash
set -euo pipefail

app="reference/todo-web"
image="localhost/todo-web:check"
volume="todo-container-check-data"
port="18080"
name="todo-container-check"

cleanup() {
	podman rm -f "$name" >/dev/null 2>&1 || true
	podman volume rm -f "$volume" >/dev/null 2>&1 || true
}
trap cleanup EXIT

podman build --format docker -f "$app/deploy/Containerfile" -t "$image" "$app"
podman volume create "$volume" >/dev/null

podman run --rm \
	--volume "$volume":/data \
	--env APP_ENV=development \
	--env SECRET_KEY=container-check-secret-at-least-32-bytes \
	--env BASE_URL="http://127.0.0.1:$port" \
	--env SECURE_COOKIES=false \
	"$image" alembic upgrade head

podman run -d --name "$name" -p "$port":8000 \
	--volume "$volume":/data \
	--env APP_ENV=development \
	--env SECRET_KEY=container-check-secret-at-least-32-bytes \
	--env BASE_URL="http://127.0.0.1:$port" \
	--env SECURE_COOKIES=false \
	"$image" >/dev/null

for _ in $(seq 1 30); do
	if curl -fsS "http://127.0.0.1:$port/health" >/dev/null; then
		echo "container health: ok"
		exit 0
	fi
	sleep 1
done

echo "container health check failed" >&2
podman logs "$name" >&2 || true
exit 1
