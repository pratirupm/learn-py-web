#!/usr/bin/env python3
"""Freeze the app-source files quoted by each book page into a checkpoint.

The behavior checkpoints in `reference/checkpoints/` prove that a rule fails on
the previous state. These source checkpoints are the app files that a page
quotes; `scripts/verify.ts` reads the page's checkpoint instead of the final
reference app.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "src" / "content" / "docs"
REFERENCE = ROOT / "reference" / "todo-web"
SOURCE = ROOT / "reference" / "checkpoints" / "source"
MARKER = re.compile(r"<!--\s*verify:\s*(.*?)\s*-->")

# Link a page to the behavior checkpoint that covers its main rule, when one
# exists. This is documentation for the mapping, not used by verify.ts.
CHECKPOINTS = {
    "part-2/the-first-app-test": "p2-01-title",
    "part-2/a-task-is-data": "p2-03-model",
    "part-2/a-store-you-can-test": "p2-05-counts",
    "part-4/filters-and-editing": "p2-04-filter",
    "part-5/accounts-and-the-schema": "p5-04-ownership",
    "part-5/passwords-and-signup": "p5-01-password",
    "part-5/csrf-and-form-intent": "p5-03-csrf",
    "part-5/your-todos": "p5-04-ownership",
    "part-6/api-tokens-and-scopes": "p6-01-scopes",
    "part-7/json-from-the-same-services": "p7-01-task-out",
}


def page_key(path: Path) -> str:
    return path.relative_to(DOCS).with_suffix("").as_posix()


def quoted_paths(path: Path) -> list[str]:
    paths: list[str] = []
    for match in MARKER.finditer(path.read_text()):
        quoted = match.group(1)
        if quoted.startswith("repo:"):
            continue
        paths.append(quoted)
    return paths


def expected() -> tuple[dict[str, dict[str, object]], dict[str, dict[str, str]]]:
    mapping: dict[str, dict[str, object]] = {}
    files: dict[str, dict[str, str]] = {}
    for page in sorted(DOCS.rglob("*.md")) + sorted(DOCS.rglob("*.mdx")):
        key = page_key(page)
        paths = quoted_paths(page)
        if not paths:
            continue
        mapping[key] = {
            "snapshot": key,
            "checkpoint": CHECKPOINTS.get(key),
        }
        files[key] = {}
        for quoted in paths:
            source = REFERENCE / quoted
            if not source.is_file():
                raise SystemExit(f"missing reference file for {key}: {quoted}")
            files[key][quoted] = source.read_text()
    return mapping, files


def build() -> None:
    mapping, files = expected()
    if SOURCE.exists():
        shutil.rmtree(SOURCE)
    SOURCE.mkdir(parents=True)
    (SOURCE / "README.md").write_text(
        "# Source checkpoints\n\n"
        "Each directory freezes the app files quoted by one book page. "
        "`scripts/verify.ts` reads these files instead of the final reference "
        "app. Run `bun run source-checkpoints:build` after changing a quoted "
        "file.\n"
    )
    for key, page_files in files.items():
        for quoted, content in page_files.items():
            target = SOURCE / key / quoted
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
    (SOURCE / "map.json").write_text(json.dumps(mapping, indent=2) + "\n")
    print(f"built {len(files)} source snapshot(s)")


def check() -> int:
    mapping, files = expected()
    problems = 0
    if not (SOURCE / "map.json").is_file():
        print("missing reference/checkpoints/source/map.json")
        return 1
    actual_map = json.loads((SOURCE / "map.json").read_text())
    if actual_map != mapping:
        print("source checkpoint map is stale; run bun run source-checkpoints:build")
        problems += 1
    for key, page_files in files.items():
        for quoted, content in page_files.items():
            target = SOURCE / key / quoted
            if not target.is_file():
                print(f"missing source snapshot: {target.relative_to(ROOT)}")
                problems += 1
            elif target.read_text() != content:
                print(f"stale source snapshot: {target.relative_to(ROOT)}")
                problems += 1
    # Remove-check: an extra page directory is a stale snapshot.
    expected_dirs = {SOURCE / key for key in files}
    for part in SOURCE.glob("part-*"):
        for page in part.iterdir():
            if page.is_dir() and page not in expected_dirs:
                print(f"stale source snapshot directory: {page.relative_to(ROOT)}")
                problems += 1
    print(f"{len(files)} source snapshot(s), {problems} problem(s).")
    return 1 if problems else 0


if __name__ == "__main__":
    if "--check" in sys.argv:
        raise SystemExit(check())
    build()
