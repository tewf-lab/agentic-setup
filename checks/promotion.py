"""One rule: when a candidate exact method takes the incumbent's place while the plan runs (issue 7), the answer is
arithmetic over records the plan already holds, never an assertion — the promotion rule its research step
(research/promotion/review.md) reads out of high-confidence policy improvement, the shadow and the break-even. Three
functions, one per question, each a refusal where the evidence is thin:

- paired_savings, what the shadow measures: the candidate plans the same k tasks beside the incumbent, its answers
  recorded and never acted on, and each task yields one number — what it cost the incumbent minus what it cost the
  candidate. The same task judged twice, never two cohorts in two weeks; records of unequal length are refused
  (ValueError), since a pair needs both halves and the shadow that wrote them owes them equal.
- promote, what the shadow must show: the mean saving discounted by the spread of the pairs. The lower confidence bound
  is mean - confidence_z * s / sqrt(n), with s the sample standard deviation — the one over n - 1 — and the
  candidate is promoted only when n reaches min_records and that bound reaches the margin. No pairs, fewer than
  min_records, or the lone pair whose spread has no n - 1 to divide by: False, and the incumbent keeps the method.
  Falling back on thin evidence is the rule, not the exception to it.
- switch_pays, what pays for the build: the plan's own arithmetic, (tasks left) times (saved per task) strictly
  greater than (the cost to build and re-plan). A tie is a refusal — a method that only pays for itself buys
  nothing — and so is a plan with nothing left to save on.

What it cannot do: it weighs cost per task and nothing else, so a candidate better on anything but cost is judged
elsewhere; the bound is the plain one over exactly the pairs it is handed, so pairs that are not independent mislead
it as surely as a margin tuned after the fact would; the margin, the confidence level and the minimum record are
numbers a caller states, and arithmetic cannot tell a stated number from an earned one; and nothing here moves a
pin — the lifecycle of an exact method (checks/lifecycle.py) does that. This module only answers whether it should.
"""
from __future__ import annotations

import math
from collections.abc import Sequence


def paired_savings(incumbent: Sequence[float], candidate: Sequence[float]) -> list[float]:
    """The shadow's record as one number per task: what the task cost the incumbent minus what it cost the
    candidate, in the records' own order. Unequal lengths are refused — ValueError — because a pair needs both
    halves, and the shadow that wrote the records owes them equal."""
    spent = list(incumbent)
    would_have = list(candidate)
    if len(spent) != len(would_have):
        raise ValueError(f"paired savings are pairs: {len(spent)} incumbent costs against {len(would_have)} "
                         f"candidate costs, and a pair needs both halves")
    return [one - other for one, other in zip(spent, would_have)]


def promote(incumbent: Sequence[float], candidate: Sequence[float], margin: float, confidence_z: float,
            min_records: int) -> bool:
    """Whether the candidate takes the incumbent's place: True only when at least min_records pairs were recorded
    and the lower confidence bound of the mean saving reaches the margin — mean - confidence_z * s / sqrt(n), with
    s the sample standard deviation, the one over n - 1. Anything thinner — no pairs, fewer than min_records, or
    the lone pair whose spread has no n - 1 to divide by — answers False, and the incumbent keeps the method."""
    savings = paired_savings(incumbent, candidate)
    n = len(savings)
    if n < 2 or n < min_records:
        return False
    mean = sum(savings) / n
    spread = math.sqrt(sum((saving - mean) ** 2 for saving in savings) / (n - 1))
    return mean - confidence_z * spread / math.sqrt(n) >= margin


def switch_pays(tasks_left: float, saved_per_task: float, build_cost: float) -> bool:
    """The break-even, before the build: whether the work still open can pay for the method. True only when
    tasks_left times saved_per_task is strictly greater than build_cost, the cost of building the candidate and
    re-planning what is open — so a tie is a refusal, and a plan with nothing left to save on refuses with it."""
    return tasks_left * saved_per_task > build_cost
