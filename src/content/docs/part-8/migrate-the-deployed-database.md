---
title: Migrate the deployed database
description: Back up, migrate, start, check, and roll back if the health check fails.
---

A migration is a production change. The order matters: back up, migrate, start,
check.

## New words

| Word | Meaning |
| --- | --- |
| deploy | replace the running app with a new version |
| rollback | return to the previous version |
| health check | a request that proves the new process answers |
| migration job | a one-off process that upgrades the schema |

## The order

1. Back up the database.
2. Run `alembic upgrade head` with the new image.
3. Start the new app.
4. Check `/health` and a real page.
5. If the check fails, restore the backup and start the previous image.

Never run the migration from the app's startup hook. A crash loop would retry a
schema change. Keep it a separate job.

## The script

<!-- verify: deploy/deploy.sh -->
```bash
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
```

`backup.sh` runs before the migration. The migration runs in a one-off container
with the same volume and environment. Only after it succeeds does Compose start
the new app.

## Roll back

Keep the previous image tag. If the health check fails:

```console
$ ./deploy.sh ghcr.io/OWNER/todo-web:<previous-tag>
$ ./restore.sh backups/<the-backup-you-just-made>.db
```

The restore stops the app, replaces the database, and starts it again. Test this
path on a staging host before you need it.

## The test

The migration suite proves the schema moves forward and back on a copy:

```console
$ uv run pytest tests/test_migrations.py -q
..                                                                       [100%]
```

The deploy script is tested on a local Podman stack in the next chapters.

## Save this step

```console
$ git add deploy/deploy.sh
$ git commit -m "Add a deploy script with a backup step"
```

Next, build the image.

## Why not on startup

If the app runs migrations at startup, a crash loop retries the same schema
change. A slow migration can block the health check. A failed migration can
leave the app half-started.

A separate one-off job makes the step visible in the deploy log. It either
finishes or fails before the new app starts.

The migration container uses the same image as the app, so the migration code and the app code are one version. Do not run an old migration tool against a new schema.

Next: [Build a Podman image](/learn-py-web/part-8/build-a-podman-image/).
