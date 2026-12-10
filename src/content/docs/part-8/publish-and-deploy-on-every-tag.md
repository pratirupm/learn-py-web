---
title: Publish and deploy on every tag
description: Build an image, push it to GHCR, and let a tag deploy it over SSH.
---

A tag is a release. The tag job builds one image, pushes it to the registry, and
deploys that exact image to the server.

## New words

| Word | Meaning |
| --- | --- |
| registry | a server that stores container images |
| GHCR | GitHub Container Registry |
| tag | a name for one image version, such as `v1.0.0` |
| environment | a GitHub deployment target with its own secrets and approvals |

## Build and push

These two files are examples for your `todo-web` repository. The book repository
keeps only its app checks workflow active. Copy these files into
`.github/workflows/` in your app repository.

<!-- verify: deploy/github/app-image.yml -->
```yaml title=".github/workflows/app-image.yml"
name: App image

on:
  push:
    branches: [main]
    tags: ["v*"]

permissions:
  contents: read
  packages: write

jobs:
  image:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Podman
        run: sudo apt-get update && sudo apt-get install -y podman
      - name: Log in to GHCR
        run: podman login ghcr.io -u "${{ github.actor }}" -p "${{ secrets.GITHUB_TOKEN }}"
      - name: Build image
        run: |
          images="ghcr.io/${{ github.repository_owner }}/todo-web:sha-${GITHUB_SHA::12}"
          if [[ "${GITHUB_REF}" == refs/tags/* ]]; then
            images="${images},ghcr.io/${{ github.repository_owner }}/todo-web:${GITHUB_REF_NAME}"
          fi
          podman build \
            --format docker \
            --file deploy/Containerfile \
            --tag "${images%%,*}" .
          for image in ${images//,/ }; do
            podman tag "${images%%,*}" "$image"
            podman push "$image"
          done
```

`GITHUB_TOKEN` can push packages when `permissions.packages` is `write`. The
image gets a commit tag and, on a git tag, a release tag.

## Deploy the tag

<!-- verify: deploy/github/app-deploy.yml -->
```yaml title=".github/workflows/app-deploy.yml"
name: App deploy

on:
  push:
    tags: ["v*"]
  workflow_dispatch:
    inputs:
      image:
        description: Image to deploy
        required: true

permissions:
  contents: read
  packages: read

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment: production
    concurrency:
      group: todo-web-production
      cancel-in-progress: false
    steps:
      - uses: actions/checkout@v4
      - name: Install SSH key
        run: |
          install -m 700 -d ~/.ssh
          printf '%s\n' "${{ secrets.DEPLOY_SSH_KEY }}" > ~/.ssh/id_ed25519
          chmod 600 ~/.ssh/id_ed25519
          ssh-keyscan -H "${{ secrets.DEPLOY_HOST }}" >> ~/.ssh/known_hosts
      - name: Deploy
        env:
          IMAGE: ${{ github.event.inputs.image || format('ghcr.io/{0}/todo-web:{1}', github.repository_owner, github.ref_name) }}
        run: |
          ssh "${{ secrets.DEPLOY_USER }}@${{ secrets.DEPLOY_HOST }}" \
            "cd '${{ secrets.DEPLOY_PATH }}' && ./deploy.sh '$IMAGE'"
```

`environment: production` is where you add required reviewers and environment
secrets. `concurrency` makes sure two deploys do not overlap.

## The secrets

| Secret | Meaning |
| --- | --- |
| `DEPLOY_HOST` | the server's hostname or IP |
| `DEPLOY_USER` | the unprivileged deploy user |
| `DEPLOY_SSH_KEY` | the private key that can run `deploy.sh` |
| `DEPLOY_PATH` | `/srv/todo-web` |

The server's `.env` holds the app secret. The GitHub secret holds the key. Do
not put either one in the repository.

## Cut a release

```console
$ git tag v1.0.0
$ git push origin v1.0.0
```

The image workflow pushes `ghcr.io/OWNER/todo-web:v1.0.0`. The deploy workflow
SSHes to the server and runs `./deploy.sh ghcr.io/OWNER/todo-web:v1.0.0`. The
script backs up, migrates, restarts, and checks `/health`.

## Roll back

Deploy the previous tag with the manual run:

```console
$ git push origin v0.9.0
```

The tag already exists, so use the workflow's `workflow_dispatch` input with
`ghcr.io/OWNER/todo-web:v0.9.0`. The script restores the previous image; use
`restore.sh` with the backup if the schema changed.

## Save this step

```console
$ git add .github/workflows/app-image.yml .github/workflows/app-deploy.yml
$ git commit -m "Publish and deploy tagged images"
```

Next, protect the data with backups.

## Why an immutable tag

A tag such as `v1.0.0` should always mean the same image. Do not overwrite it
with a rebuild. If you need a fix, publish `v1.0.1`.

The commit tag (`sha-...`) is for traceability. The release tag is for people
and deploy scripts.

Next: [Back up and restore](/learn-py-web/part-8/back-up-and-restore/).
