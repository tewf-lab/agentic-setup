"""One method for issue 1: the session's work comes from a queue the program builds, never from a list a person
writes into the prompt. The queue is read straight off every register of open work — the issues, the DAG tasks, the
briefs' "Done when", the requests not yet filed — an item is worked, whatever the working changed is filed back, and
the run stops at a fixed point: a rebuild of the queue offers nothing the seat can act on. Four parts:

- build_queue(sources), the queue: every item the registers hold that is not closed, not waiting, not blocked, and
  whose every dependency is closed, ordered by priority with the low number first, ties by id, each id once. A
  register marks an item closed with the status "done" (or "closed"), waiting with "waiting" or "blocked", and
  blocked with a truthy blocked_reason or blocked field; a dependency is met when some register holds the item it
  names closed, so a name no register closes holds the dependent back.
- at_fixed_point(sources), the stop state: the rebuilt queue is empty. Open work the seat cannot act on — a blocked
  item, one waiting on someone else — does not hold the run back from it.
- coverage(done_count, open_at_start, created_count), the measure: what the run closed over what it faced — the
  items the registers held open at the start plus the items the work created along the way. Nothing faced answers
  None, since a ratio over an empty run is no ratio.
- work_to_fixed_point(sources, step_fn, max_steps=100), the loop: build the queue, work its first item through
  step_fn(item, sources), count what the step returns as created, file a returned item the step left unfiled into
  the register the worked item came from, and rebuild — to the fixed point, or to the cap when max_steps steps are
  spent with actionable work left. The report says which: fixed_point, done_ids in the order worked, created,
  coverage over the run's own counts, and stopped_by, "fixed_point" or "cap".

What it cannot do: the queue orders only what a register states, so a register that lies about done lies to the
queue; no source proves that a register which gains items while it is worked converges, so the cap is what bounds a
run that creates faster than it closes — termination here is bought, not proved; coverage counts what the registers
state, so work finished outside them is invisible to the measure; and the loop works one item at a time, the single
linear seat — the step closes its own items, and the loop trusts the registers on what that means.
"""
from __future__ import annotations

from collections.abc import Callable

_CLOSED = frozenset({"done", "closed"})
_WAITING = frozenset({"waiting", "blocked"})


def _entries(sources: dict) -> list[dict]:
    """Every item the registers hold, register order then list order. A register is a list of items, and a source
    that holds anything else holds no work this queue reads."""
    entries: list[dict] = []
    for bucket in sources.values():
        if isinstance(bucket, (list, tuple)):
            entries.extend(entry for entry in bucket if isinstance(entry, dict))
    return entries


def _once(entries: list[dict]) -> list[dict]:
    """The registers read as one backlog: each id once, the first register that holds it wins. An item with no id
    is not work a run can report, so it is not on the backlog either."""
    seen: set = set()
    unique: list[dict] = []
    for entry in entries:
        entry_id = entry.get("id")
        if entry_id is None or entry_id in seen:
            continue
        seen.add(entry_id)
        unique.append(entry)
    return unique


def _is_closed(item: dict) -> bool:
    """Whether a register marks the item done."""
    status = item.get("status")
    return isinstance(status, str) and status.strip().lower() in _CLOSED


def _is_blocked(item: dict, closed: set) -> bool:
    """Whether the seat cannot act on the item now: the register says it is waiting, gives a blocked reason, or
    names a dependency no register holds closed — a name nothing closes is unmet, and an unmet dependency blocks."""
    if item.get("blocked_reason") or item.get("blocked"):
        return True
    status = item.get("status")
    if isinstance(status, str) and status.strip().lower() in _WAITING:
        return True
    return any(dep not in closed for dep in (item.get("deps") or ()))


def _priority(item: dict) -> float:
    """The item's priority, the low number first; an item that states none goes last."""
    value = item.get("priority")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return float("inf")
    return value


def _closed_ids(sources: dict) -> set:
    """The ids some register marks done: the set a dependency is met against."""
    return {entry.get("id") for entry in _entries(sources) if entry.get("id") is not None and _is_closed(entry)}


def build_queue(sources: dict) -> list[dict]:
    """The queue, built by reading the registers, never a prompt: every backlog item that is not closed, not
    waiting, not blocked, with every dependency closed — ordered by priority with the low number first, ties by id.
    The items are the registers' own, never copies, so a step that works one writes through to its register."""
    closed = _closed_ids(sources)
    queue = [item for item in _once(_entries(sources)) if not _is_closed(item) and not _is_blocked(item, closed)]
    queue.sort(key=lambda item: (_priority(item), str(item.get("id"))))
    return queue


def at_fixed_point(sources: dict) -> bool:
    """The stop state: a rebuild of the queue offers nothing the seat can act on. Open work the seat cannot act on
    does not hold the run back from it — a blocked item stays open, and the measure shows it."""
    return not build_queue(sources)


def coverage(done_count: int, open_at_start: int, created_count: int) -> float | None:
    """The measure of a worked set: what the run closed over what it faced — the items the registers held open at
    the start plus the items the run created along the way. Nothing faced answers None: a ratio needs a denominator,
    and an empty run has none."""
    faced = open_at_start + created_count
    if faced <= 0:
        return None
    return done_count / faced


def _file(sources: dict, origin: dict, new_item: dict) -> None:
    """Files what the run created and the step left unfiled: into the register the worked item came from, or the
    first register when that item is in none. An id some register already holds stays where it is — the step filed
    it, and filing it twice would work it twice."""
    if not isinstance(new_item, dict):
        return
    new_id = new_item.get("id")
    if new_id is not None and any(entry.get("id") == new_id for entry in _entries(sources)):
        return
    for bucket in sources.values():
        if isinstance(bucket, list) and any(entry is origin for entry in bucket):
            bucket.append(new_item)
            return
    for bucket in sources.values():
        if isinstance(bucket, list):
            bucket.append(new_item)


def work_to_fixed_point(sources: dict, step_fn: Callable[[dict, dict], list | None], max_steps: int = 100) -> dict:
    """The loop, one item at a time: build the queue, work its first item through step_fn(item, sources), count
    what the step returns as created, file what it left unfiled, and rebuild — until the rebuild is empty, the
    fixed point, or max_steps steps are spent with actionable work left, the cap. The report says which: whether
    the run reached its fixed_point, the ids it worked in order, what the steps created, the coverage over the
    run's own counts, and what stopped it. The step closes what it finishes; the loop trusts the registers to say
    what is done, and works whatever they still offer."""
    open_at_start = sum(1 for item in _once(_entries(sources)) if not _is_closed(item))
    done_ids: list[str] = []
    created = 0
    steps = 0
    queue = build_queue(sources)
    while queue and steps < max_steps:
        item = queue[0]
        steps += 1
        made = step_fn(item, sources)
        if made is None:
            made = ()
        if isinstance(made, dict):
            made = (made,)
        for new_item in made:
            created += 1
            _file(sources, item, new_item)
        done_ids.append(item["id"])
        queue = build_queue(sources)
    fixed_point = not queue
    return {
        "fixed_point": fixed_point,
        "done_ids": done_ids,
        "created": created,
        "coverage": coverage(len(done_ids), open_at_start, created),
        "stopped_by": "fixed_point" if fixed_point else "cap",
    }
