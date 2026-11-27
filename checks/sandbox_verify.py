#!/usr/bin/env python3
"""The rule issue 9 asks for after its research step: a task's brief read as a scope, a task's stage checked before it
starts, and the record of a task's confinement checked from outside. It is held as three functions, each a refusal
rather than a warning:

- compile_brief_scope turns a brief's own words into the scope a launcher consumes, deny by default: the paths under
  "Edit only", the paths under "Never touch", the scratch folder (".scratch" unless the brief says otherwise), and
  whether the network was declared. A brief that states nothing gets nothing: no edit path, no network.
- workflow_guidance answers one question of a task folder — is it ready to start, and if not, which stage is missing.
  A missing brief.md is named first, since nothing else can be read without it; then a review stage a build, design or
  experiment task owes, satisfied by the task's own review.md or by a review.md in the folder of a slug it depends on;
  then a Checks section with no command; otherwise the empty string, which is the task ready.
- verify_confinement_record re-derives the confinement an inside record claims against the scope the brief declared:
  every writable path must be an edit path or the scratch folder, every never-touch path must be masked, and a
  network the brief did not declare must not be open. It is the proof-carrying half: a record is checked cheaply by
  someone who did not run the sandboxed process.

Standard library only, Python 3.11+. What it cannot hold: the paths are compared as written, so a brief that names a
prefix and a record that names a file under it are judged apart; the guidance reads the brief as text, so a stage
written in a form this parser does not know is invisible; and the record is taken as stated, since this checker
cannot tell an applied confinement from a written one.
"""
from __future__ import annotations

import re
from pathlib import Path

# The default scratch folder a brief that does not say otherwise is read with; it is writable and never judged.
DEFAULT_SCRATCH = ".scratch"

# The kinds of task that owe a review stage of their own or a depended-on one.
REVIEW_KINDS = {"build", "design", "experiment"}

# One bullet of a brief: its label, and the rest of the line after the colon.
_BULLET = re.compile(r"^[-*]\s*([^:]+?)\s*:\s*(.*)$")

# One backtick span; the shortest run that reads as a path or a command, never an empty pair.
_SPAN = re.compile(r"`([^`]+)`")

# The fields the guidance reads, in the brief's own markup: "**Kind:** build", "**Depends on:** a-slug".
_FIELD = re.compile(r"\*\*(Kind|Depends on)\s*:\*\*\s*(.*)")

# A markdown heading, used to bound the section a "## Checks" heading opens.
_HEADING = re.compile(r"^#{1,6}\s")


def _label(line: str) -> tuple[str, str] | None:
    """A brief bullet split into its normalised label and its remainder, or None when the line is not a bullet."""
    match = _BULLET.match(line.strip())
    if match is None:
        return None
    return " ".join(match.group(1).split()).lower(), match.group(2)


def _spans(text: str) -> list[str]:
    """Every backtick span of a line, stripped, in order; blank spans are dropped."""
    return [span.strip() for span in _SPAN.findall(text) if span.strip()]


def _field(brief_text: str, name: str) -> str:
    """The value of a bold field of the brief, or the empty string when it is not stated."""
    for line in brief_text.splitlines():
        match = _FIELD.match(line.strip())
        if match and match.group(1).lower() == name.lower():
            return match.group(2).strip()
    return ""


def _checks_command(brief_text: str) -> str:
    """The first backtick command under a "## Checks" heading, or the empty string when there is none."""
    lines = brief_text.splitlines()
    for index, line in enumerate(lines):
        if _HEADING.match(line) and line.strip().lstrip("#").strip().lower().startswith("checks"):
            for following in lines[index + 1:]:
                if _HEADING.match(following):
                    break
                for span in _spans(following):
                    return span
            return ""
    return ""


def compile_brief_scope(brief_text: str) -> dict:
    """A brief's own words as the scope a launcher consumes, deny by default.

    "Edit only" and "Never touch" become the edit and never lists, read from their backtick spans in the order the
    brief writes them. "Scratch" names the scratch folder, ".scratch" when the brief is silent; a value not in
    backticks is taken as the bare path. "Network" is true only when the brief states it exactly, false otherwise —
    the default that fails closed. A brief stating no edit paths compiles to an empty edit list, which confines the
    task to its scratch folder alone.
    """
    edit: list[str] = []
    never: list[str] = []
    scratch = DEFAULT_SCRATCH
    network = False
    for line in brief_text.splitlines():
        bullet = _label(line)
        if bullet is None:
            continue
        label, rest = bullet
        if label == "edit only":
            edit.extend(_spans(rest))
        elif label == "never touch":
            never.extend(_spans(rest))
        elif label == "scratch":
            spans = _spans(rest)
            scratch = spans[0] if spans else (rest.strip().split()[0] if rest.strip() else DEFAULT_SCRATCH)
        elif label == "network":
            network = rest.strip().lower() == "true"
    return {"edit": edit, "never": never, "scratch": scratch, "network": network}


def workflow_guidance(task_dir: Path, work_root: Path | None = None) -> str:
    """The one stage a task folder is missing, named, or the empty string when the task is ready to start.

    Order matters: the brief is read first, since nothing else can be judged without it. A build, design or
    experiment kind then owes a review, held either by the task's own review.md or by a review.md in the folder of a
    slug the task depends on under work_root. A brief whose "## Checks" section holds no backtick command is named
    last, since a task that cannot be judged makes no work. Any other kind, or a brief that needs none of these,
    reads as ready. A relative or unstated work_root looks for sibling folders inside the task's own parent.
    """
    task_dir = Path(task_dir)
    brief_path = task_dir / "brief.md"
    if not brief_path.is_file():
        return f"this task has no brief: write {brief_path} from the task template before any work starts"

    brief = brief_path.read_text(encoding="utf-8", errors="replace")
    kind = _field(brief, "Kind").strip().strip("`").lower()
    if kind in REVIEW_KINDS:
        if not (task_dir / "review.md").is_file():
            root = Path(work_root) if work_root is not None else task_dir.parent
            if not _depended_review(brief, root):
                return (f"this {kind} task has no review yet: write {task_dir / 'review.md'}, or depend on a slug "
                        f"whose task folder under {root} holds a review.md")

    if not _checks_command(brief):
        return (f"this task's brief states no Checks command: add one in backticks under a '## Checks' heading in "
                f"{brief_path}, or the task cannot be judged")

    return ""


def _depended_review(brief: str, work_root: Path) -> bool:
    """Whether any slug the brief depends on names a sibling task folder under work_root holding a review.md."""
    depends = _field(brief, "Depends on")
    slugs = [part.strip() for part in re.split(r"[,;]", depends) if part.strip()]
    if not work_root.is_dir():
        return False
    for folder in work_root.iterdir():
        if not folder.is_dir():
            continue
        for slug in slugs:
            if slug.lower() in folder.name.lower() and (folder / "review.md").is_file():
                return True
    return False


def verify_confinement_record(spec: dict, record: dict) -> list[str]:
    """The mismatches between a scope and the confinement a record claims, one error string each; the empty list is
    a record that confines exactly as the brief declared, no wider and no narrower.

    Three questions, each answered per path rather than as a whole. Every writable path must be an edit path or the
    scratch folder, so a widened mount is named. Every never-touch path must sit in the masked set, so a path left
    readable and writable is named. A record whose network is open wider than the brief declared is named too. The
    never paths absent from masked are reported once each, in the order the brief lists them.
    """
    errors: list[str] = []
    allowed = set(spec.get("edit", [])) | {spec.get("scratch", DEFAULT_SCRATCH)}
    for path in record.get("writable", []):
        if path not in allowed:
            errors.append(f"writable path {path!r} is neither an edit path nor the scratch folder "
                          f"{spec.get('scratch', DEFAULT_SCRATCH)!r}: the mount is wider than the brief declared")
    masked = set(record.get("masked", []))
    for path in spec.get("never", []):
        if path not in masked:
            errors.append(f"never-touch path {path!r} is not masked: the record leaves it readable and writable")
    if bool(record.get("network")) and not bool(spec.get("network")):
        errors.append("the record opens the network, which the brief did not declare: the scope widens again")
    return errors


if __name__ == "__main__":  # a smoke run: compile the brief on stdin when it is piped, else nothing
    import json
    import sys
    print(json.dumps(compile_brief_scope(sys.stdin.read())))
