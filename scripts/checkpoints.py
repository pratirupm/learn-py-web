#!/usr/bin/env python3
"""Run the checkpoint sequences.

Each probe is the newest test from a checkpoint. It must fail on the previous
snapshot and pass on its own. The full authenticated app is the final auth
checkpoint; it runs the real suite instead of a small probe.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "reference"
SINGLE_PROJECT = REFERENCE / "todo-web"
AUTH_PROJECT = REFERENCE / "todo-web-auth"

FOUNDATION_IDS = [f"f{i:02d}" for i in range(11)]
SINGLE_IDS = [f"{i:02d}" for i in range(14)]
AUTH_IDS = [f"a{i:02d}" for i in range(9)]

FOUNDATION_PROBES = FOUNDATION_IDS[1:]
SINGLE_PROBES = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "11", "12"]
AUTH_PROBES = AUTH_IDS[1:8]

ACCEPTED_FAILURES = (
    "ImportError",
    "AttributeError",
    "AssertionError",
    "DID NOT RAISE",
    "Failed:",
)


def run(
    command: list[str],
    cwd: Path,
    pythonpath: Path | None = None,
) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    if pythonpath is not None:
        environment["PYTHONPATH"] = str(pythonpath)
    else:
        environment.pop("PYTHONPATH", None)
    return subprocess.run(
        command,
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )


def single_python() -> str:
    return sys.executable


def auth_python_command() -> list[str]:
    return [
        "uv",
        "run",
        "--project",
        str(AUTH_PROJECT),
        "--no-sync",
        "python",
    ]


def probe_command(python: list[str]) -> list[str]:
    return [*python, "-m", "pytest", "-q", "tests/test_step.py"]


def passed_count(output: str) -> int:
    match = re.search(r"(\d+) passed", output)
    return int(match.group(1)) if match else 0


def reason(output: str) -> str:
    for line in reversed(output.splitlines()):
        stripped = line.strip()
        if stripped.startswith("E   ") or "Error" in stripped or "assert" in stripped:
            return stripped.replace("E   ", "")[:100]
    return "failed"


def looks_like_expected_failure(output: str) -> bool:
    if any(token in output for token in ("SyntaxError", "IndentationError")):
        return False
    if "ModuleNotFoundError: No module named 'pydantic'" in output:
        return False
    if "ModuleNotFoundError: No module named 'argon2'" in output:
        return False
    return any(token in output for token in ACCEPTED_FAILURES)


def run_sequence(
    label: str,
    base: Path,
    ids: list[str],
    probes: list[str],
    python: list[str],
) -> tuple[int, int, list[str]]:
    problems: list[str] = []
    checked = 0
    probes_run = 0

    for step in probes:
        previous = ids[ids.index(step) - 1]
        current = base / step
        prior = base / previous

        own = run(probe_command(python), cwd=current, pythonpath=current / "src")
        if own.returncode != 0:
            problems.append(f"{label}/{step}: own probe failed\n{own.stdout}\n{own.stderr}")
            continue

        previous_run = run(
            probe_command(python),
            cwd=current,
            pythonpath=prior / "src",
        )
        probes_run += 1
        if previous_run.returncode == 0:
            problems.append(
                f"{label}/{previous}: new probe {step} passed on the previous state"
            )
            continue
        if not looks_like_expected_failure(previous_run.stdout + previous_run.stderr):
            problems.append(
                f"{label}/{previous}: unexpected probe failure\n"
                f"{previous_run.stdout}\n{previous_run.stderr}"
            )
            continue

        checked += passed_count(own.stdout)
        print(
            f"{label}/{step}: ok — {passed_count(own.stdout)} test(s) passed\n"
            f"  new test on {previous}: failed as expected ({reason(previous_run.stdout)})"
        )

    return checked, probes_run, problems


def main() -> None:
    build = run(
        [single_python(), str(ROOT / "scripts" / "build_checkpoints.py")],
        cwd=ROOT,
    )
    if build.returncode != 0:
        print(build.stdout)
        print(build.stderr)
        raise SystemExit("could not build checkpoints")

    problems: list[str] = []
    total_checks = 0
    total_probes = 0

    foundation_checks, foundation_probes, foundation_problems = run_sequence(
        "foundation",
        REFERENCE / "foundation-checkpoints",
        FOUNDATION_IDS,
        FOUNDATION_PROBES,
        [single_python()],
    )
    total_checks += foundation_checks
    total_probes += foundation_probes
    problems.extend(foundation_problems)

    single_checks, single_probes, single_problems = run_sequence(
        "single",
        REFERENCE / "checkpoints",
        SINGLE_IDS,
        SINGLE_PROBES,
        [single_python()],
    )
    total_checks += single_checks
    total_probes += single_probes
    problems.extend(single_problems)

    auth_checks, auth_probes, auth_problems = run_sequence(
        "auth",
        REFERENCE / "auth-checkpoints",
        AUTH_IDS,
        AUTH_PROBES,
        auth_python_command(),
    )
    total_checks += auth_checks
    total_probes += auth_probes
    problems.extend(auth_problems)

    full = run(
        [
            *auth_python_command(),
            "-m",
            "pytest",
            "--cov",
            "--cov-fail-under=90",
            "-o",
            "addopts=",
        ],
        cwd=AUTH_PROJECT,
    )
    if full.returncode != 0:
        problems.append(f"auth/a08: full app failed\n{full.stdout}\n{full.stderr}")
    else:
        print(f"auth/a08: ok — full authenticated app: {passed_count(full.stdout)} tests")

    print(
        f"\n{total_probes} prior-step probes, {total_checks} checkpoint tests, "
        f"and the full auth suite."
    )

    if problems:
        for problem in problems:
            print(f"\n{problem}")
        raise SystemExit(1)

    print("All checkpointed behaviors fail on the previous checkpoint and pass on their own.")


if __name__ == "__main__":
    main()
