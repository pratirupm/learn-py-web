#!/usr/bin/env bash
set -euo pipefail

app="reference/todo-web"
deploy="$app/deploy"
project="todo-compose-check"
image="localhost/todo-web:check"
http_port="18081"
https_port="18443"

cleanup() {
	(cd "$deploy" && podman-compose -p "$project" -f compose.yaml down -v >/dev/null 2>&1) || true
	podman volume rm -f "${project}_todo-data" "${project}_caddy-data" "${project}_caddy-config" >/dev/null 2>&1 || true
	rm -f "$deploy/.env"
}
trap cleanup EXIT

podman build --format docker -f "$deploy/Containerfile" -t "$image" "$app" >/dev/null

cat > "$deploy/.env" <<ENV
DOMAIN=localhost
HTTP_PORT=$http_port
HTTPS_PORT=$https_port
TODO_IMAGE=$image
APP_ENV=production
DATABASE_PATH=/data/todos.db
SECRET_KEY=compose-check-secret-at-least-32-bytes
BASE_URL=https://localhost:$https_port
SECURE_COOKIES=true
TRUST_PROXY=true
LOG_FORMAT=json
ENV

(cd "$deploy" && podman-compose -p "$project" -f compose.yaml up -d >/dev/null)

app_container="$(podman ps --filter "label=io.podman.compose.project=$project" --format '{{.Names}}' | grep '_app_' | head -1)"
if [[ -z "$app_container" ]]; then
	echo "app container not found" >&2
	exit 1
fi
podman exec "$app_container" alembic upgrade head >/dev/null

for _ in $(seq 1 30); do
	if curl -k -fsS "https://localhost:$https_port/health" >/dev/null; then
		echo "compose health: ok"
		exit 0
	fi
	sleep 1
done

echo "compose health check failed" >&2
(cd "$deploy" && podman-compose -p "$project" -f compose.yaml logs --tail 50 >&2) || true
exit 1
