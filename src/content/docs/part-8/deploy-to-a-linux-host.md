---
title: Deploy to a Linux host
description: Point DNS at a server, install Podman, and run the Compose stack.
---

This chapter assumes a small Linux server you control and a domain name. The
commands are for a Debian or Ubuntu host. The app is the same image you tested.

## New words

| Word | Meaning |
| --- | --- |
| DNS | the records that point a name at an IP address |
| firewall | the rules that decide which ports are reachable |
| linger | a systemd setting that keeps a user service running after logout |
| environment file | a file with secrets and settings, readable only by the service |

## Before the server

Create an `A` record for `todo.example.com` that points at the server's IPv4
address. If you use IPv6, add an `AAAA` record too. Wait for the record to
resolve:

```console
$ dig +short todo.example.com
203.0.113.10
```

Open only HTTP and HTTPS in the firewall:

```console
$ sudo ufw allow 80/tcp
$ sudo ufw allow 443/tcp
$ sudo ufw enable
```

SSH should already be allowed. Do not expose the app's port 8000.

## Install Podman

```console
$ ssh deploy@203.0.113.10
$ sudo apt-get update
$ sudo apt-get install -y podman podman-compose
$ podman --version
podman version 6.1.3
```

The book uses rootless Podman. To let Caddy bind ports 80 and 443 as a normal
user, allow unprivileged low ports:

```console
$ sudo sysctl -w net.ipv4.ip_unprivileged_port_start=0
$ echo 'net.ipv4.ip_unprivileged_port_start=0' | \
    sudo tee /etc/sysctl.d/99-podman-ports.conf
```

This is a host-level trade-off. If your policy forbids it, run the stack as
root or put another proxy in front on ports 8080/8443.

## Put the files in place

```console
$ sudo mkdir -p /srv/todo-web
$ sudo chown deploy:deploy /srv/todo-web
$ exit
$ scp -r deploy/* deploy@203.0.113.10:/srv/todo-web/
```

Create `/srv/todo-web/.env` from `deploy/.env.example`. Set a real domain, a
random 32-byte secret, and the image tag. Then lock it down:

```console
$ chmod 600 /srv/todo-web/.env
```

## Run it

```console
$ cd /srv/todo-web
$ ./deploy.sh ghcr.io/OWNER/todo-web:v1.0.0
...
healthy: https://todo.example.com/health
$ curl -fsS https://todo.example.com/health
ok
$ curl -sI https://todo.example.com/login | grep -i strict-transport
strict-transport-security: max-age=31536000; includeSubDomains
```

Caddy obtains the certificate. The app trusts the proxy headers because
`TRUST_PROXY=true` is set in the environment file.

## Start at boot

Save this unit as `deploy/todo-web.service` in the project:

<!-- verify: deploy/todo-web.service -->
```ini title="deploy/todo-web.service"
[Unit]
Description=Todo web stack
Wants=network-online.target
After=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/srv/todo-web
ExecStart=/usr/bin/podman-compose -f compose.yaml up -d
ExecStop=/usr/bin/podman-compose -f compose.yaml down
TimeoutStartSec=300

[Install]
WantedBy=default.target
```

Install it as a user service:

```console
$ mkdir -p ~/.config/systemd/user
$ cp /srv/todo-web/todo-web.service ~/.config/systemd/user/
$ systemctl --user daemon-reload
$ systemctl --user enable --now todo-web.service
$ sudo loginctl enable-linger deploy
```

`enable-linger` starts the user service at boot, before anyone logs in.

## Save this step

```console
$ git add deploy/todo-web.service
$ git tag deploy-v1
$ git push origin deploy-v1
```

Next, automate the image and the deploy on every tag.

## What can go wrong

DNS can point at the wrong host. The firewall can block port 443. The `.env`
file can have a short secret. The image tag can be missing from the registry.
The health check is the final test; the logs tell you which step failed.

Keep the previous image tag and a backup. A deploy you cannot reverse is not a
deploy.

Next: [Publish and deploy on every tag](/learn-py-web/part-8/publish-and-deploy-on-every-tag/).
