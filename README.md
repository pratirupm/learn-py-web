# Learn Python Web with Tests

A book about Python, tests, and the web. We build a server-rendered todo app one
failing test at a time: Flask, htpy, Pydantic, SQLAlchemy, PugSQL, SQLite,
Bootstrap 5, and a small local theme. No frontend framework, no build step, and
no JavaScript required.

The book is live at <https://pratirupm.github.io/learn-py-web/>. It is 31 chapters in seven parts: Python from zero, a single-user app,
then accounts and security. The reference apps are tested, the code quotes are
verified, and the checkpoints prove each new behavior fails on the previous
state.

## The site

```console
$ bun install
$ bun dev
```

The dev server runs at <http://localhost:4321/learn-py-web/>.

## Checks

```console
$ bun run lint         # house style
$ bun run stats        # prose word counts
$ bun run verify       # quoted code matches the reference apps
$ bun run concepts     # Python terms introduced in order
$ bun run checkpoints  # 28 prior-step probes + the full auth suite
$ bun run app:check    # single-user: format, ruff, ty, tests, coverage
$ bun run app:auth-check # accounts: format, ruff, ty, tests, coverage
$ bun run check        # Astro check, lint, verify, concepts, stats
$ bun run build        # production site
$ bun run links        # internal links in the built site
```

## Layout

```text
src/content/docs/           the book: start pages, seven parts, appendices
src/styles/                 fonts and theme
public/fonts/               0xProto woff2 files and OFL license
public/images/              screenshots of the finished app
scripts/                    prose lint, stats, links, verify, checkpoints
reference/todo-web/         the tested single-user app
reference/todo-web-auth/    the tested accounts/security app
reference/foundation-checkpoints/  First Python behavior snapshots
reference/checkpoints/             single-user behavior snapshots
reference/auth-checkpoints/        accounts behavior snapshots
STYLE.md                    house style for every page
CODE-STYLE.md               Python and web conventions
SECURITY.md                 threat model and controls
TESTING.md                  test layers and fixtures
OPERATIONS.md               runbook for a small deployment
PERFORMANCE.md              budgets and measurements
VERIFICATION.md             toolchain and results
```

## Reference apps

```console
$ cd reference/todo-web
$ uv sync --locked
$ uv run pytest --cov --cov-fail-under=90
$ uv run python -m todo_web
```

`reference/todo-web-auth` uses the same commands with `todos-auth.db` and the
accounts routes.

## Checkpoints

```console
$ bun run checkpoints
```

The runner builds small behavior snapshots, runs the newest test on the previous
snapshot (it must fail), and runs it on its own snapshot (it must pass). The
authenticated app's full suite is the final checkpoint. Steps 10 (the socket
harness) and 13 (release) have no new API; they are not probed.

## License

The code is MIT-licensed. The prose is copyright the author. The bundled
0xProto font is under the SIL Open Font License; see `public/fonts/OFL.txt`.
The apps also bundle Inter under the same license in each
`src/todo_web/static/fonts/` directory. Bootstrap is MIT-licensed.
