#!/usr/bin/env python3
"""One role: build and check one Rattle crate, and answer pass or fail with the failing obligations.

An agent calls it as an exact oracle: the proof checker judges the crate, not a model. The crate is copied into a
built Rattle checkout (rattle/agent_checks/), built with Bazel, and removed. Before the build, the crate is refused
if it could get a pass without proofs: a BUILD.bazel that does more than declare one rattle_binary on the standard
library, a foreign function, a link, or no `ensures` clause at all. After it, any printed axiom is a failure.

What a pass does not say: that the contract says what you meant. A weak contract passes, so read the contracts.

Usage: python3 checks/rattle_check.py --rattle CHECKOUT CRATE_DIR
JSON on stdout; exit 0 pass, 1 fail, 2 error (the check could not run).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
RULES = "//bazel:rules.bzl"
CODES = {"pass": 0, "fail": 1, "error": 2}

_ERROR = re.compile(r"^error(?:\[\w+\])?: (.*)")
_AT = re.compile(r"^\s*--> (.+?):(\d+):(\d+)")
_GOAL = re.compile(r"^\s+goal (\S+), line (\d+) : (.*)")


def build_file_problems(text: str) -> list[str]:
    """Why a BUILD.bazel is refused: only the load of the rules and one rattle_binary on the library are allowed."""
    try:
        body = ast.parse(text).body
    except SyntaxError as error:
        return [f"BUILD.bazel does not parse: {error.msg}"]
    problems, binaries = [], 0
    for statement in body:
        call = statement.value if isinstance(statement, ast.Expr) else None
        name = call.func.id if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) else None
        if name == "load":
            values = [arg.value for arg in call.args if isinstance(arg, ast.Constant)]
            if values != [RULES, "rattle_binary"] or len(call.args) != 2 or call.keywords:
                problems.append(f"BUILD.bazel may only load rattle_binary from {RULES}")
        elif name == "rattle_binary" and not call.args:
            binaries += 1
            for keyword in call.keywords:
                try:
                    value = ast.literal_eval(keyword.value)
                except ValueError:
                    value = None
                if keyword.arg == "name" and isinstance(value, str) and re.fullmatch(r"\w+", value):
                    continue
                if keyword.arg == "deps" and isinstance(value, list) and all(
                        isinstance(dep, str) and dep.startswith("//library/") for dep in value):
                    continue
                problems.append(f"BUILD.bazel: rattle_binary may not set {keyword.arg} like this")
        else:
            problems.append(f"BUILD.bazel holds a statement that is not allowed, line {statement.lineno}")
    if binaries != 1:
        problems.append(f"BUILD.bazel declares {binaries} rattle_binary rules, not 1: a library alone proves nothing")
    return problems


def crate_problems(crate: Path) -> list[str]:
    """Why a crate is refused before it is built."""
    build = crate / "BUILD.bazel"
    if not build.is_file():
        return ["no BUILD.bazel in the crate"]
    problems = build_file_problems(build.read_text(encoding="utf-8", errors="replace"))
    ensures = 0
    for path in sorted(crate.rglob("*")):
        where = path.relative_to(crate).as_posix()
        if path.is_symlink():
            problems.append(f"{where} is a link")
        elif path.name in ("BUILD", "BUILD.bazel") and path != build or path.suffix == ".bzl":
            problems.append(f"{where} is a second build file")
        elif path.suffix in (".rt", ".rs"):
            code = re.sub(r"//[^\n]*", "", path.read_text(encoding="utf-8", errors="replace"))
            if re.search(r"\bextern\b", code):
                problems.append(f"{where} declares a foreign item: its contract would be an axiom")
            ensures += len(re.findall(r"\bensures\b", code))
    if not ensures:
        problems.append("no ensures clause: a pass would say nothing about what the code computes")
    return problems


def parse_output(output: str) -> tuple[list[dict], list[dict]]:
    """The diagnostics and the open goals that a build printed."""
    obligations, goals = [], []
    for line in output.splitlines():
        error, at, goal = _ERROR.match(line), _AT.match(line), _GOAL.match(line)
        if error:
            obligations.append({"message": error.group(1), "file": None, "line": None})
        elif at and obligations and obligations[-1]["file"] is None:
            obligations[-1].update(file=at.group(1), line=int(at.group(2)))
        elif goal:
            goals.append({"name": goal.group(1), "line": int(goal.group(2)), "claim": goal.group(3)})
    return obligations, goals


def judge(returncode: int, output: str, axioms: list[str]) -> dict:
    """The verdict of one build. A failed build with no diagnostic of the checker is an error, not a fail."""
    obligations, goals = parse_output(output)
    result = {"obligations": obligations, "open_goals": goals, "axioms": axioms}
    if returncode == 0 and axioms:
        return {"verdict": "fail", "reason": "the proof rests on axioms", **result}
    if returncode == 0:
        return {"verdict": "pass", "reason": "every obligation is proved", **result}
    if obligations:
        return {"verdict": "fail", "reason": "the checker refuses the crate", **result}
    tail = " | ".join(output.strip().splitlines()[-3:])
    return {"verdict": "error", "reason": f"the build failed with no diagnostic, exit {returncode}: {tail}", **result}


def _answer(verdict: str, reason: str) -> dict:
    return {"verdict": verdict, "reason": reason, "obligations": [], "open_goals": [], "axioms": []}


def check(rattle: Path, crate: Path, bazel: str = "bazel", timeout: int = 900, any_commit: bool = False) -> dict:
    """Copy the crate into the checkout, build it, judge, and remove the copy."""
    workspace = rattle / "rattle"
    if not workspace.is_dir():
        return _answer("error", f"{rattle} is not a Rattle checkout: no rattle/ folder")
    if not crate.is_dir():
        return _answer("error", f"{crate} is not a folder")
    if shutil.which(bazel) is None:
        return _answer("error", f"{bazel} is not installed")
    if not any_commit:
        head = subprocess.run(["git", "-C", str(rattle), "rev-parse", "HEAD"], capture_output=True, text=True)
        if head.stdout.strip() != PIN:
            return _answer("error", f"the checkout is not at the pinned commit {PIN}")
    problems = crate_problems(crate)
    if problems:
        return _answer("fail", "; ".join(problems))
    (workspace / "agent_checks").mkdir(exist_ok=True)
    holder = Path(tempfile.mkdtemp(prefix="run_", dir=workspace / "agent_checks"))
    name = crate.resolve().name
    started = time.monotonic()
    try:
        shutil.copytree(crate, holder / name)
        package = f"agent_checks/{holder.name}/{name}"
        run = subprocess.run([bazel, "build", "--color=no", "--curses=no", f"//{package}"], cwd=str(workspace),
                             capture_output=True, text=True, errors="replace", timeout=timeout)
        outputs = workspace / "bazel-bin" / package
        axioms = [line for path in sorted(outputs.rglob("*.axioms"))
                  for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
        result = judge(run.returncode, run.stdout + run.stderr, axioms)
    except subprocess.TimeoutExpired:
        result = _answer("error", f"no verdict within {timeout} s")
    except OSError as error:
        result = _answer("error", f"the check could not run: {error}")
    finally:
        shutil.rmtree(holder, ignore_errors=True)
    result["seconds"] = round(time.monotonic() - started, 1)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("crate", type=Path, help="the crate's folder: BUILD.bazel, src/, specs/, proofs/")
    parser.add_argument("--rattle", type=Path, default=os.environ.get("RATTLE_ROOT"),
                        help="a built Rattle checkout (default: $RATTLE_ROOT)")
    parser.add_argument("--bazel", default="bazel")
    parser.add_argument("--timeout", type=int, default=900, help="seconds; the first build checks the library")
    parser.add_argument("--any-commit", action="store_true", help="accept a checkout at another commit than the pin")
    args = parser.parse_args(argv)
    if args.rattle is None:
        result = _answer("error", "no checkout: give --rattle or set RATTLE_ROOT")
    else:
        result = check(args.rattle, args.crate, args.bazel, args.timeout, args.any_commit)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return CODES[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())
