# House style

Every page in this book follows these rules. Short paragraphs, one idea at a
time, nothing to trip over. `bun run lint` enforces the hard rules; the rest is
craft, checked by reading each step as a person who has written a little code
but has never put an application on the web.

## Who this book is for

Readers who can already program in another language: variables, functions,
loops, lists, and enough terminal to run a command. They have never written
Python, used Git, built a web server, used a database, or written a test.
Every page is written for a smart, motivated person meeting this material for
the first time. Comparisons to other languages are allowed; a specific previous
language is never assumed.

## The voice

- **“We” build together; “you” type and decide.** Never “I”.
- **Plain words first.** Jargon only when the build needs it, defined right
  where it first appears.
- **Short sentences, short paragraphs** (2–4 sentences).
- **Warm, never condescending.** If something looks strange, say so and explain
  it.
- Contractions are fine. Light humor is fine. Exclamation marks, rarely.
- Do not use “just”, “simply”, “obviously”, “of course”, or “easy”. They make a
  stuck reader feel stupid.

## Step anatomy

Most teaching steps follow the same shape. A setup, review, or release page may
add no new behavior; it runs the existing suite instead.

1. **Opening: 2–4 short paragraphs.** What we’re adding, why it matters.
2. **New words.** A short table of the Python and web words this step
   introduces.
3. **The behavior.** One sentence that states the contract the test will check.
4. **Write the failing test.** The test code, the file, the command, and the
   real failure output.
5. **Make it pass.** The smallest change, the command, and the real passing
   output.
6. **Clean up.** Rename, split, or simplify while the test protects the
   behavior.
7. **If something went wrong.** Real messages and the fix.
8. **Save this step.** A short Git sequence.
9. **Going deeper.** Optional depth at the end, wrapped in `<details>`.
10. **A one-line closing** that points at what’s next.

Target length: **300–1,400 words** for a First Python step, **300–2,000 words**
for an app or security step. Code blocks and terminal transcripts are not prose.

## Hard rules (enforced by `bun run lint`)

- **No repository history in prose:** no commit hashes, run IDs, or references
  to this repository's own automation. Part 8 teaches CI/CD deliberately.
- **No test-state vocabulary:** “red test”, “green test”, “checkpoint”. A test
  *fails* or *passes*. “Tag” means a Git tag.
- **No chapter-number cross references.** Use “later”, “in a moment”, “as we
  just saw”.
- **No time estimates.**
- **No invented output.** Every command and line of output comes from a real run
  on the pinned toolchain.
- **No assumed Python.** Every Python, Git, SQL, HTTP, and web word is defined
  where it first appears. “As you know”, “recall that”, and “obviously” are
  banned.
- **No deprecated packages.** Use the versions in the reference lockfiles.
- **No JavaScript framework.** The finished todo app works with JavaScript
  disabled. A small local script only enhances the theme switch, password
  reveal, and request-id copy.
- **One local stylesheet on top of Bootstrap.** Bootstrap 5.3 supplies the
  components; `app.css` supplies the neutral palette, Inter, spacing, and light
  and dark tokens. No CSS build step.
- **No inline script or inline style.** Scripts and styles come from files under
  `/static/`, so the strict CSP holds.
- **No template files.** HTML is written with htpy components in Python.
- **uv only.** Do not teach `pip install`, `python -m venv`, or
  `requirements.txt`.

## Code presentation

- **File quotes carry a title:** ` ```python title="src/todo_web/domain.py" `.
- **Quotes are verified.** A file quote carries a marker directly above the
  fence:

  ```
  <!-- verify: src/todo_web/domain.py -->
  ```python title="src/todo_web/domain.py"
  ```
  ```

  A block that intentionally shows code not in the final app uses
  `<!-- no-verify: reason -->`.

- **Terminal blocks show the `$` prompt.** Commands are `$`-prefixed; output
  follows exactly as it appeared.
- **Git output is real too.** Hashes and paths will differ; say so.
- **Elisions are a lone `...` line** inside a block.
- **Keep blocks small** — aim for 25 lines or fewer.
- **Every code block is followed by at least one sentence.**

## Asides

- `:::tip` — advice that makes life easier.
- `:::note` — context that prevents confusion.
- `:::caution` — something that will bite, with the fix.
- `<details>` — “Going deeper” depth, at step end only.

## Vocabulary

| Avoid | Prefer |
| --- | --- |
| instantiate, invoke, utilize, leverage | create, call, use |
| prior to, in order to | before, to |
| refactor | clean up the code |
| execute | run |
| repo | repository, project |
| red test, green test | a failing test, a passing test |
| checkpoint | commit, save the state |
| easy, trivial | small, short, gentle, familiar |
| endpoint (first use) | the URL the server answers |

## Checklist for every step

- [ ] Opening is plain-language, short, and free of meta
- [ ] Every new Python or web word is defined at first use
- [ ] The behavior is one sentence before the test
- [ ] The test is written and shown failing before the code
- [ ] One idea per section
- [ ] Every code block has a following “what to look at” sentence
- [ ] Errors get their real message and a plain-language fix
- [ ] Git words are defined at first use
- [ ] No banned vocabulary
- [ ] No chapter numbers, no repository metadata, no time estimates
- [ ] “Going deeper” is genuinely skippable
- [ ] Length within 300–1,400 (First Python) or 300–2,000 (app/security)
- [ ] Code still matches the reference app (`bun run verify` is clean)
