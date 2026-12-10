# Learn Python Web with Tests

One FastAPI app, built one failing test at a time. It starts as a single-user
todo list and grows into an authenticated app with a server-rendered MPA, a
bearer-token JSON API, database migrations, and a production deployment.

The book is live at <https://pratirupm.github.io/learn-py-web/>. It is 42
chapters in eight parts: Python from zero, the app core, the MPA, the full todo
loop, accounts, security, the API, and production.

## The site

```console
$ bun install
$ bun dev
```

The dev server runs at <http://localhost:4321/learn-py-web/>.

## The app

```console
$ cd reference/todo-web
$ uv sync --locked
$ uv run alembic upgrade head
$ uv run uvicorn todo_web:create_app --factory --reload
```

The MPA is at <http://127.0.0.1:8000/>. The API docs are at
<http://127.0.0.1:8000/api/docs>.

## Checks

```console
$ bun run lint         # house style
$ bun run stats        # prose word counts
$ bun run source-checkpoints  # page snapshots are current
$ bun run verify       # quoted code matches each page's app snapshot
$ bun run concepts     # Python terms introduced in order
$ bun run checkpoints  # 11 behavior snapshots: fail on previous, pass on own
$ bun run check        # Astro check, lint, source checkpoints, verify, checkpoints, concepts, stats
$ bun run app:check    # format, ruff, ty, tests, coverage, audit
$ bun run app:migrate-check    # upgrade/downgrade on a copy
$ bun run app:container-check  # build, migrate, run, health
$ bun run app:backup-check     # back up and inspect the snapshot
$ bun run app:compose-check    # app + Caddy, HTTPS health
$ bun run app:image    # build the Podman image
$ bun run app:compose  # run the stack with Caddy
$ bun run build        # production site
$ bun run links        # internal links in the built site
```

The app has service, web, API, migration, security, and cross-interface tests.
The deploy files live in `reference/todo-web/deploy/`.

## Layout

```text
src/content/docs/           the book: start pages, eight parts, appendices
src/styles/                 fonts and theme
public/fonts/               0xProto woff2 files and OFL license
public/images/              screenshots of the finished app
scripts/                    prose lint, stats, links, verify, concepts
reference/todo-web/         the one tested app: MPA, API, migrations, deploy
reference/checkpoints/      behavior snapshots and per-page source snapshots
.github/workflows/          book deploy and reference-app checks
reference/todo-web/deploy/github/  reader examples: app checks, image, deploy
STYLE.md                    house style for every page
CODE-STYLE.md               Python and web conventions
SECURITY.md                 threat model and controls
TESTING.md                  test layers and fixtures
OPERATIONS.md               runbook for a small deployment
PERFORMANCE.md              budgets and measurements
VERIFICATION.md             toolchain and results
```

## Reference app

```console
$ cd reference/todo-web
$ uv sync --locked
$ uv run pytest --cov --cov-fail-under=90
$ uv run python -m todo_web
```

The app uses Python 3.14, FastAPI, httpx, Pydantic 2, async SQLAlchemy,
`aiosqlite`, Alembic, htpy, and Bootstrap 5.3. The deploy uses Podman, Compose,
Caddy, GitHub Actions, GHCR, and SSH.
