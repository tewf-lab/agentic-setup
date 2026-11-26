"""One specification: the lifecycle of an exact method (issue 5), so a method is proven once and nothing proven is
ever swapped underneath.

An exact method is "a proven algorithm with its tests: an assignment, a schedule, a check", answering for "its
proof, or its tests as the oracle" (workflow.md); the standard makes one the engine of delegation (S2) and of a
role (S10). The lifecycle runs on one registry and holds three steps and one refusal, the oracle replayed at every
step that would move the pin, never remembered:

- record: a method is born when its first version is recorded — a version is a body, the algorithm as a callable,
  with the cases that judge it, its oracle, and its cost_per_correct, the non-negative figure of what one correct
  answer on that version's benchmark costs. The first version is 1, every later one is above every recorded one,
  and recording is publishing a candidate: the registry does not judge a version, a pin or a bump does.
- pin: the consumer sets the pin on one recorded version, the one that did the work, and only when that version's
  own cases all hold, replayed now. A pin is set once and moves by bump alone.
- bump: the pin's only move — to the newest recorded version above it whose own cases all hold and whose
  cost_per_correct is strictly below the pinned one's. A passing bump moves the pin; a failing bump is refused with
  the version and the case that failed, a candidate no cheaper refused with both figures quoted, the pin where it
  was.
- replace: not a step. A recorded version is immutable, so recording a number at or below the highest recorded is
  the refused replacement — even a body that passes its own oracle, since that swaps the artifact under a proven
  name, and the swap is what the lifecycle exists to refuse. A different algorithm arrives as a new version, which
  the bump decides, or as a new method under a new name with its own lifecycle.

What it cannot do: the oracle is equality on a body's return — body(*args) == expected — so an oracle that needs
more than equality writes its cases in its own terms first; the cases run in this process with no timeout, so a
body that never returns stops the lifecycle with it; the oracle judges only what its cases look at, so a passing
bump is proven no further than its cases; the cost_per_correct is a figure the recorder states, never one the
lifecycle measures, so a cheaper bump is trusted no further than the benchmark the figure was taken on; the
registry holds one pin per method, a second consumer holding its own registry; and there is no rollback, since the
pin climbs with the versions — a pin that must go down is a judgement about the work, which the lifecycle does not
make.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


class Refused(Exception):
    """A step of the lifecycle the rules refuse; the reason names the rule and the version it guards."""


_MISSING = object()   # the cost_per_correct nobody stated, told apart from every value one could state


@dataclass(frozen=True)
class Version:
    """One recorded version of one exact method: the body and the cases that judge it, under a number that never
    changes, with what one correct answer on that version's benchmark costs."""
    method: str
    number: int
    body: Callable[..., Any]
    cases: tuple[tuple[tuple, Any], ...]
    cost_per_correct: float

    def fails(self) -> list[str]:
        """The cases the body does not hold, one line each in the cases' order; an empty list is the oracle passed."""
        failed = []
        for i, (args, expected) in enumerate(self.cases, 1):
            try:
                got = self.body(*args)
            except Exception as error:
                failed.append(f"case {i} raised {type(error).__name__}: {error}")
                continue
            if got != expected:
                failed.append(f"case {i}: {args!r} gave {got!r}, wanted {expected!r}")
        return failed


class Lifecycle:
    """The exact methods of one instance, each with its recorded versions and its pin: the registry the lifecycle
    runs on."""

    def __init__(self) -> None:
        self._recorded: dict[str, list[Version]] = {}
        self._pins: dict[str, Version] = {}

    def record(self, method: str, number: int, body: Callable[..., Any], cases,
               cost_per_correct: float = _MISSING) -> Version:
        """A version into the registry: the birth of the method at 1, or a new version above every recorded one.
        A number at or below the highest recorded is the refused replacement, whatever the body and however it
        tests — a recorded version is immutable. Every version carries its cost_per_correct, the non-negative
        number of what one correct answer on its benchmark costs; a missing or unnumbered cost is refused."""
        if not isinstance(method, str) or not method.strip():
            raise Refused(f"a method is named: record() takes the method's name, got {method!r}")
        if isinstance(number, bool) or not isinstance(number, int) or number < 1:
            raise Refused(f"a version of {method} is numbered 1, 2, 3, ...: got {number!r}")
        if not callable(body):
            raise Refused(f"the body of version {number} of {method} is the algorithm: a callable, got {body!r}")
        cases = tuple(cases)
        if not cases or not all(isinstance(c, tuple) and len(c) == 2 and isinstance(c[0], tuple) for c in cases):
            raise Refused(f"version {number} of {method} carries its oracle: cases are (args, expected) pairs, "
                          f"at least one")
        if cost_per_correct is _MISSING:
            raise Refused(f"version {number} of {method} carries its cost: record() takes cost_per_correct, the "
                          f"non-negative number of what one correct answer on the version's benchmark costs, and "
                          f"none was given")
        if isinstance(cost_per_correct, bool) or not isinstance(cost_per_correct, (int, float)) \
                or not cost_per_correct >= 0:
            raise Refused(f"version {number} of {method} carries its cost: cost_per_correct is a non-negative "
                          f"number, the cost of one correct answer on the version's benchmark, got "
                          f"{cost_per_correct!r}")
        recorded = self._recorded.get(method, [])
        if recorded and number <= recorded[-1].number:
            raise Refused(f"replacement refused: version {number} of {method} would write over the recorded versions "
                          f"(the highest is version {recorded[-1].number}), and a recorded version is immutable — a "
                          f"changed algorithm arrives as a new version above version {recorded[-1].number} or as a "
                          f"new method under a new name")
        if not recorded and number != 1:
            raise Refused(f"{method} is born at version 1, not version {number}")
        version = Version(method, number, body, cases, cost_per_correct)
        self._recorded.setdefault(method, []).append(version)
        return version

    def pin(self, method: str, number: int) -> Version:
        """The consumer's first pin: one recorded version, the one that did the work, named only when that
        version's own cases all hold, replayed now. A method already pinned moves its pin by bump alone, never
        here."""
        recorded = self._recorded.get(method)
        if not recorded:
            raise Refused(f"nothing recorded under {method!r}: a pin names a recorded version")
        pinned = self._pins.get(method)
        if pinned is not None:
            raise Refused(f"the pin of {method} is at version {pinned.number} and moves only by bump")
        version = next((v for v in recorded if v.number == number), None)
        if version is None:
            raise Refused(f"version {number} of {method} is not recorded: a pin names a recorded version")
        failed = version.fails()
        if failed:
            raise Refused(f"pin refused: version {number} of {method} fails its oracle ({'; '.join(failed)})")
        self._pins[method] = version
        return version

    def bump(self, method: str) -> Version:
        """The pin's only move: to the newest recorded version above it whose own cases all hold and whose
        cost_per_correct is strictly lower than the pinned version's, replayed like a pin's. A failing bump is
        refused with the version and the case that failed; a candidate that is no cheaper is refused with both
        costs named; either way the pin is unmoved."""
        pinned = self._pins.get(method)
        if pinned is None:
            if method not in self._recorded:
                raise Refused(f"nothing recorded under {method!r}")
            raise Refused(f"{method} has no pin: a bump moves a pin, so pin a version first")
        later = [v for v in self._recorded[method] if v.number > pinned.number]
        if not later:
            raise Refused(f"nothing recorded above version {pinned.number} of {method}: record the next version "
                          f"to bump to")
        passing = [v for v in later if not v.fails()]
        if not passing:
            failed = later[-1].fails()
            raise Refused(f"bump refused: version {later[-1].number} of {method} fails its oracle "
                          f"({failed[0]}) — the pin stays at version {pinned.number}")
        cheaper = [v for v in passing if v.cost_per_correct < pinned.cost_per_correct]
        if not cheaper:
            candidate = passing[-1]
            raise Refused(f"bump refused: version {candidate.number} of {method} has cost_per_correct "
                          f"{candidate.cost_per_correct}, not strictly below the "
                          f"{pinned.cost_per_correct} of version {pinned.number}, so it is no cheaper per correct "
                          f"answer — the pin stays at version {pinned.number}")
        self._pins[method] = cheaper[-1]
        return cheaper[-1]

    def pinned(self, method: str) -> Version | None:
        """The pin of the method, the version that did the work; None while nothing is pinned."""
        return self._pins.get(method)

    def versions(self, method: str) -> tuple[Version, ...]:
        """The method's recorded versions, ascending; empty when nothing is recorded under the name."""
        return tuple(self._recorded.get(method, ()))