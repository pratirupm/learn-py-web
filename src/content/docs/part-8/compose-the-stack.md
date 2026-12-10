---
title: Compose the stack
description: Run the app and Caddy together with podman-compose and local TLS.
---

One container is not a deployment. The app and the proxy need a network, a
shared configuration, and a restart policy.

## New words

| Word | Meaning |
| --- | --- |
| Compose | a file that describes several containers as one stack |
| reverse proxy | a server that accepts public traffic and forwards it to the app |
| TLS | encryption for HTTP, also called HTTPS |
| volume | storage that survives a container restart |

## The Compose file

<!-- verify: deploy/compose.yaml -->
```yaml title="deploy/compose.yaml"
services:
  app:
    image: ${TODO_IMAGE:-localhost/todo-web:latest}
    build:
      context: ..
      dockerfile: deploy/Containerfile
    env_file: .env
    volumes:
      - todo-data:/data
    restart: unless-stopped
    expose:
      - "8000"
    healthcheck:
      test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"]
      interval: 30s
      timeout: 5s
      retries: 3
      start_period: 10s

  caddy:
    image: docker.io/library/caddy:2
    depends_on:
      - app
    ports:
      - "${HTTP_PORT:-80}:80"
      - "${HTTPS_PORT:-443}:443"
    environment:
      DOMAIN: ${DOMAIN:-localhost}
    volumes:
      - ./Caddyfile:/etc/caddy/Caddyfile:ro,Z
      - caddy-data:/data
      - caddy-config:/config
    restart: unless-stopped

volumes:
  todo-data:
  caddy-data:
  caddy-config:
```

The app is not published directly. Only Caddy has host ports. The database lives
on the `todo-data` volume.

The `:ro,Z` on the Caddyfile is an SELinux label. On a host without SELinux it
is harmless; on Fedora it is what lets Caddy read the file.

## The Caddyfile

<!-- verify: deploy/Caddyfile -->
```caddyfile title="deploy/Caddyfile"
{$DOMAIN:localhost} {
	encode zstd gzip
	reverse_proxy app:8000

	header {
		Strict-Transport-Security "max-age=31536000; includeSubDomains"
		X-Content-Type-Options "nosniff"
		X-Frame-Options "DENY"
		Referrer-Policy "same-origin"
		-Server
	}

	log {
		output stdout
		format filter {
			request>uri regexp "^/reset-password/[^?]+" "/reset-password/[redacted]"
		}
	}
}
```

For a real domain, Caddy obtains and renews a certificate automatically. For
`localhost`, Caddy uses its internal CA, so local HTTPS works without a public
certificate.

The log filter replaces the reset token in `/reset-password/<token>` before the
URI is written. The app redacts the same path; the proxy and the app agree.

## Run it

```console
$ cd deploy
$ cp .env.example .env
$ # edit DOMAIN, TODO_IMAGE, and SECRET_KEY
$ podman-compose -f compose.yaml up -d
$ podman exec todo-web_app_1 alembic upgrade head
$ curl -k -fsS https://localhost:8443/health
ok
```

The `-k` is only for the local internal certificate. On a real domain, use a
normal `curl`.

## Check the headers

```console
$ curl -k -sI https://localhost:8443/login | grep -iE "content-security|strict-transport|x-frame|x-content"
content-security-policy: default-src 'self'; ...
strict-transport-security: max-age=31536000; includeSubDomains
x-content-type-options: nosniff
x-frame-options: DENY
```

## Save this step

```console
$ git add deploy/compose.yaml deploy/Caddyfile
$ git commit -m "Run the app behind Caddy"
```

Next, run the checks on every push.

## Why Caddy in front

The app listens on an internal port. Caddy owns the public ports, obtains the
certificate, and adds the proxy headers. The app trusts those headers only when
`TRUST_PROXY=true`.

This split also gives you one place to change TLS, compression, and access
logs. The app keeps serving HTML and JSON.

The app service has no host port. Only Caddy is reachable from outside. That is the network boundary, and it is easier to reason about than a firewall rule on every container.

The volumes are named, not bind mounts. Podman creates them under the user data directory. A backup script refers to the name, so the path does not matter. The Caddy volumes hold the certificate and its account key; losing them only means Caddy obtains a new certificate.

Next: [Check every push](/learn-py-web/part-8/check-every-push/).
