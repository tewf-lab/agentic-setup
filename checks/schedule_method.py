"""One rule: which agent runs which task at the least cost per passed job (issue 4), the answer read out of the ledger
the plan already holds and never asserted — the estimator, the assignment and the gap detector its research step
(research/dag-scheduling/review.md) reads out of per-class pass rates and the cost of a correct job. Four functions,
one per question, each refusing where the evidence is absent:

- p_pass, what an agent's chance on a class is: the Laplace rule of succession over the judged rows — the passes plus
  one over the attempts plus two — so an unseen pair answers with the flat prior of one half rather than a guess, and
  rows the oracle never judged (a rate limit, say) are ignored, since a row without a verdict is not evidence.
- expected_cost, what a call costs in money: the mean cost of the judged rows for the pair, and where the pair has
  none, the agent's stated default cost, so a capability nothing has measured still carries a price.
- cost_per_correct, what a passed job costs: the money of a call plus the time it takes priced at an hourly rate,
  divided by the chance it passes — the metric the whole assignment minimizes, so a cheap agent that rarely passes and
  an expensive one that always passes are weighed by the same number.
- assign_min_cost, the assignment itself: each task to the capable agent — one whose classes name the task's class
  and whose chance reaches the quality floor — whose cost per correct job is smallest, ties broken by the order the
  agents were handed, and ValueError when no agent qualifies at all, since a task nobody can hold is refused, not
  dropped.

And detect_gaps, the report beside the assignment: the (class, agent) pairs whose judged attempts reach the minimum
and whose plain pass rate falls under the floor, sorted by class and then agent, each a finding of the shape the plan
records. What it cannot do: the rates are estimates from the rows handed in, so a thin ledger misleads it as surely as
a stale one would; the costs are whatever the rows or the agents state, and arithmetic cannot tell a measured number
from a guessed one; and nothing here runs a task or spends a dollar — this module only says who should, and the
planner acts on the answer.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence

_JUDGED = ("pass", "fail")


def _judged(rows: Iterable[Mapping], job_class: str, agent_name: str) -> list[Mapping]:
    """The rows that answer for one (class, agent) pair: those of the class, by the agent, whose oracle judged the
    call. A row the oracle never judged — a rate limit, say — is not evidence and is left out."""
    return [
        row
        for row in rows
        if row.get("class") == job_class
        and row.get("agent") == agent_name
        and row.get("oracle") in _JUDGED
    ]


def p_pass(rows: Sequence[Mapping], job_class: str, agent_name: str) -> float:
    """An agent's chance of passing a class, by the Laplace rule of succession: the judged passes plus one over the
    judged attempts plus two. An unseen pair answers with the flat prior of one half, and rows without a verdict are
    ignored."""
    judged = _judged(rows, job_class, agent_name)
    passes = sum(1 for row in judged if row.get("oracle") == "pass")
    attempts = len(judged)
    return (passes + 1) / (attempts + 2)


def expected_cost(rows: Sequence[Mapping], job_class: str, agent_dict: Mapping) -> float:
    """What a call to the agent on the class costs in money: the mean cost of the judged rows for the pair, and where
    the ledger holds none, the agent's stated default cost, so a pair nothing has measured still carries a price."""
    judged = _judged(rows, job_class, str(agent_dict.get("name")))
    if judged:
        return sum(float(row.get("cost", 0.0)) for row in judged) / len(judged)
    return float(agent_dict.get("default_cost", 0.0))


def cost_per_correct(
    rows: Sequence[Mapping], job_class: str, agent_dict: Mapping, usd_per_hour: float = 0.0
) -> float:
    """What a passed job costs with this agent: the money of one call plus the time it takes priced at the hourly
    rate, divided by the chance the call passes. The metric the assignment minimizes, so cheap-and-seldom and
    dear-and-sure are weighed by the same number."""
    money = expected_cost(rows, job_class, agent_dict)
    seconds = float(agent_dict.get("seconds", 0.0))
    return (money + usd_per_hour * seconds / 3600.0) / p_pass(rows, job_class, str(agent_dict.get("name")))


def assign_min_cost(
    tasks: Sequence[Mapping],
    agents: Sequence[Mapping],
    rows: Sequence[Mapping],
    quality_floor: float = 0.0,
) -> dict[str, str]:
    """Each task's id mapped to the name of the cheapest capable agent: one whose classes name the task's class and
    whose chance on it reaches the quality floor, ranked by cost per correct job, ties broken by the order the agents
    were handed. A task no agent qualifies for is refused with ValueError, not dropped."""
    plan: dict[str, str] = {}
    for task in tasks:
        job_class = task.get("class")
        best_name: str | None = None
        best_cost: float | None = None
        for agent in agents:
            classes = agent.get("classes") or []
            if job_class not in classes:
                continue
            if p_pass(rows, job_class, str(agent.get("name"))) < quality_floor:
                continue
            cost = cost_per_correct(rows, job_class, agent)
            if best_cost is None or cost < best_cost:
                best_cost = cost
                best_name = str(agent.get("name"))
        if best_name is None:
            raise ValueError(f"no agent is capable of class {job_class!r} at quality floor {quality_floor}")
        plan[task.get("id")] = best_name
    return plan


def detect_gaps(
    rows: Sequence[Mapping], pass_floor: float = 0.5, min_attempts: int = 5
) -> list[dict[str, object]]:
    """The (class, agent) pairs worth a look: those whose judged attempts reach the minimum and whose plain pass rate
    falls under the floor, one finding each with the class, the agent, the attempts and the rate, sorted by class and
    then agent. The rate is the raw passes over attempts, not the prior-smoothed one."""
    counted: dict[tuple[str, str], list[int]] = {}
    for row in rows:
        if row.get("oracle") not in _JUDGED:
            continue
        key = (str(row.get("class")), str(row.get("agent")))
        tally = counted.setdefault(key, [0, 0])
        tally[0] += 1
        if row.get("oracle") == "pass":
            tally[1] += 1
    gaps: list[dict[str, object]] = []
    for (job_class, agent_name), (attempts, passes) in counted.items():
        if attempts >= min_attempts and passes / attempts < pass_floor:
            gaps.append(
                {
                    "class": job_class,
                    "agent": agent_name,
                    "attempts": attempts,
                    "pass_rate": passes / attempts,
                }
            )
    gaps.sort(key=lambda gap: (gap["class"], gap["agent"]))
    return gaps
