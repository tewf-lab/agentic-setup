#!/usr/bin/env python3
"""One role: the acceptance test of this repository, a command that exits 0 when the repository does its job.

The job is stated in scope.md: hold an implementation to the standard. The command passes when three things hold:
the standard has eleven well-formed practices (each with a name, a requirement and a source), the unit tests of
checks/ pass, and the instance checker accepts an instance. By default the instance is fixtures/instance-ok; the
negative fixture fixtures/instance-bad (a practice unmapped, a mapped file missing, a test that fails) must make the
command exit non-zero.

Usage: python3 checks/acceptance.py [--instance DIR]
One line per failed condition on stdout, then "accepted" or "rejected"; exit 0 when accepted, 1 when rejected.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PRACTICES = 11  # the number of practices the standard states
KEYS = ("name", "requires", "source")


def standard_problems() -> list[str]:
    """What is wrong with standard.toml: unreadable, not eleven practices, or a practice missing a key."""
    try:
        with open(ROOT / "standard.toml", "rb") as handle:
            practices = tomllib.load(handle).get("practice", {})
    except (OSError, tomllib.TOMLDecodeError) as error:
        return [f"standard.toml cannot be read: {error}"]
    problems = []
    if len(practices) != PRACTICES:
        problems.append(f"standard.toml holds {len(practices)} practices, not {PRACTICES}")
    for pid, practice in practices.items():
        for key in KEYS:
            if not str(practice.get(key, "")).strip():
                problems.append(f"standard.toml: {pid} has no {key}")
    return problems


def run(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=str(ROOT), capture_output=True, text=True, errors="replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--instance", type=Path, default=HERE / "fixtures" / "instance-ok",
                        help="the instance the checker must accept (default: fixtures/instance-ok)")
    args = parser.parse_args(argv)
    problems = standard_problems()
    tests = run([sys.executable, "-m", "unittest", "discover", "-s", "checks", "-p", "test*.py"])
    if tests.returncode != 0:
        tail = " | ".join(tests.stderr.strip().splitlines()[-3:])
        problems.append(f"unit tests failed, exit {tests.returncode}: {tail}")
    checked = run([sys.executable, "checks/instance.py", "--instance", str(args.instance)])
    if checked.returncode != 0:
        lines = [line for line in checked.stdout.splitlines() if line.startswith("error")] or [checked.stderr.strip()]
        problems.append(f"instance {args.instance} rejected, exit {checked.returncode}")
        problems.extend(f"  {line}" for line in lines)
    for problem in problems:
        print(problem)
    print("rejected" if problems else "accepted")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
