#!/usr/bin/env bash
set -euo pipefail

image="${1:?pass the image tag, for example ghcr.io/owner/todo-web:v1}"
domain="${DOMAIN:?set DOMAIN}"
cd "$(dirname "$0")"

podman pull "$image"

volume="${TODO_VOLUME:-todo-web_todo-data}"
if podman volume exists "$volume"; then
	./backup.sh backups
fi

podman run --rm \
	--env-file .env \
	--volume "$volume":/data \
	"$image" \
	alembic upgrade head

TODO_IMAGE="$image" podman-compose -f compose.yaml up -d

for _ in $(seq 1 30); do
	if curl -fsS "https://${domain}/health" >/dev/null; then
		echo "healthy: https://${domain}/health"
		exit 0
	fi
	sleep 2
done

echo "health check failed; recent app logs:" >&2
podman-compose -f compose.yaml logs --tail 50 app >&2
exit 1
