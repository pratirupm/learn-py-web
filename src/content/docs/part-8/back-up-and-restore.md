---
title: Back up and restore
description: Use SQLite's backup API, keep copies off the host, and rehearse a restore.
---

A database backup is not a copy of the file while the app is writing. SQLite
has a backup API for that reason.

## New words

| Word | Meaning |
| --- | --- |
| backup | a copy that can restore the database |
| restore | replace the live database with a backup |
| off-host | stored on a different machine |
| rehearsal | a restore you run before you need it |

## The backup script

<!-- verify: deploy/backup.sh -->
```bash title="deploy/backup.sh"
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
```

`-i` keeps the heredoc open. `--user 0` lets the one-off container write the
host backup directory. The app container still runs as `app`.

## Run it

```console
$ TODO_IMAGE=localhost/todo-web:test TODO_VOLUME=todo-web_todo-data ./backup.sh backups
wrote /backup/todos-20261210T025655Z.db
$ ls -lh backups
-rw-r--r--. 1 pratirupm pratirupm 64K ... todos-20261210T025655Z.db
```

## Restore

<!-- verify: deploy/restore.sh -->
```bash title="deploy/restore.sh"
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
```

The app is stopped before the file is replaced. The WAL and shared-memory files
are removed so SQLite does not mix an old log with a new database.

## Rehearse it

```console
$ ./restore.sh backups/todos-20261210T025655Z.db
restored /data/todos.db
$ curl -k -fsS https://localhost:8443/health
ok
```

A backup you have never restored is a hope. Restore into a staging stack and
read a task before you trust it.

## Schedule it

Save the service and the timer as `deploy/todo-web-backup.service` and
`deploy/todo-web-backup.timer`:

<!-- verify: deploy/todo-web-backup.service -->
```ini title="deploy/todo-web-backup.service"
[Unit]
Description=Back up the todo database

[Service]
Type=oneshot
WorkingDirectory=/srv/todo-web
ExecStart=/srv/todo-web/backup.sh /srv/backups
```

<!-- verify: deploy/todo-web-backup.timer -->
```ini title="deploy/todo-web-backup.timer"
[Unit]
Description=Daily todo database backup

[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

Install both files in the deploy user's systemd directory, then enable the
timer:

```console
$ mkdir -p ~/.config/systemd/user
$ cp deploy/todo-web-backup.service deploy/todo-web-backup.timer ~/.config/systemd/user/
$ systemctl --user daemon-reload
$ systemctl --user enable --now todo-web-backup.timer
```

Copy the backups off the host with `rsync` or your provider's snapshot tool.
Keep more than one day.

## Save this step

```console
$ git add deploy/backup.sh deploy/restore.sh deploy/todo-web-backup.service deploy/todo-web-backup.timer
$ git commit -m "Add backup and restore drills"
```

The app is built, tested, deployed, and backed up. That is the whole loop.

## A backup is not a copy

Copying a SQLite file while the app is writing can capture a half-finished
transaction. The backup API takes a consistent snapshot. That is why the script
uses `source.backup(target)` instead of `cp`.

Keep the backup off the host. A disk failure takes the database and the copy on
the same disk.

## Check yourself

Create a task, back up, delete the task, and restore. The task is back. Then
restore the same backup twice. The second restore produces the same state, not a
duplicate.

A restore should be boring. Rehearse it until it is.

The timer runs as the deploy user. The backup directory must be writable by that user, and the off-host copy must not reuse the same credentials as the app.

Next: [Where next](/learn-py-web/appendix/where-next/).
