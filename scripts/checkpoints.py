#!/usr/bin/env python
"""Run each behavior snapshot against the previous snapshot and itself.

A checkpoint directory has `src/checkpoint.py` and `tests/test_step.py`.
The new test must fail when `checkpoint` resolves to the previous snapshot's
source, and pass when it resolves to its own source.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKPOINTS = ROOT / "reference" / "checkpoints"


def snapshot_dirs() -> list[Path]:
    return sorted(
        path for path in CHECKPOINTS.iterdir() if path.is_dir() and path.name.startswith("p")
    )


def run(snapshot: Path, test: Path) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(snapshot / "src")
    return subprocess.run(
        [sys.executable, "-m", "pytest", str(test), "-q", "-p", "no:cacheprovider"],
        cwd=ROOT,
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def main() -> int:
    directories = snapshot_dirs()
    failures = 0
    checked = 0

    for index, directory in enumerate(directories):
        test = directory / "tests" / "test_step.py"
        if not test.exists():
            continue
        checked += 1
        previous = directories[index - 1]
        before = run(previous, test)
        after = run(directory, test)
        label = directory.name

        if before.returncode == 0:
            failures += 1
            print(f"FAIL {label}: test passed on previous snapshot {previous.name}")
            print(before.stdout)
        elif after.returncode != 0:
            failures += 1
            print(f"FAIL {label}: test did not pass on its own snapshot")
            print(after.stdout)
            print(after.stderr)
        else:
            print(f"ok   {label}: fails on {previous.name}, passes on itself")

    print(f"\n{checked} checkpoint(s), {failures} failure(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
