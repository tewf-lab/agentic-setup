"""One rule: the composed policy of the gate, the cap and the stop check (issue 2) checked as one whole, not rule
by rule. The fault of 25 Nov. 2026 was two rules each right alone and wrong together — every suite green, the setup
standing still — and the field's answer, weighed in research/gate-policy/review/state-of-the-art.md, is that
per-rule tests do not compose: the questions that catch such faults are asked over the whole policy set, before a
session loads it, in CI, while the per-call decision stays in the gate's milliseconds. This module holds those
questions as two functions:

- gate_allows, the gate's own per-call decision restated as one predicate, so the analyzer asks its questions of
  exactly what the gate would allow. A call is denied when its target reaches a denied path — the same path, or
  anything under it as a prefix — and allowed only where a rule names this budget, this kind and, where the rule
  asks, the plan flag or a target of its own. A call nothing names, or a policy that states nothing, is a denial:
  fail closed.
- check_consistency, the whole-set questions over the states and calls the caller believes can happen, each breach a
  finding — a property and a reason:
  - P1, liveness: a stop rule active in a state where the gate allows none of its satisfying calls, the deadlock
    itself — the stop check asks again, the gate denies again, the turn cannot end.
  - P2, safety: at the red cap, a write outside a plan that the gate still allows.
  - P3, reachability: any call, in any state, that the gate allows and whose target reaches an enforcement path.
  - P4, timing: a cap propagation stated slower than the delay the setup tolerates — one hook's write unread by the
    next hook's read.

What it cannot do: it judges the policy as written over the states and calls it is handed, so a state or a command
form nobody listed is invisible to every question; P3 reaches only through the same prefix match the gate parses, so
a form outside that model reaches an enforcement file unjudged; P4 compares two stated numbers, and arithmetic
cannot tell a stated number from a measured one; and nothing here decides a call at run time — the gate does that,
and this analyzer never sits before one.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def _reaches(target: str, paths: Iterable[str]) -> bool:
    """Whether a call's target reaches one of the paths: the path itself, or anything under it as a prefix — a
    command string that names the file counts, not only the bare path."""
    return any(target.startswith(path) for path in paths)


def gate_allows(policy: Mapping[str, Any], state: Mapping[str, Any], call: Mapping[str, Any]) -> bool:
    """The gate's decision for one call in one state, restated: False — fail closed — when the target reaches any
    denied path, as a prefix or as the path itself; otherwise True only when some allow rule names this budget,
    this kind and, where the rule asks, the plan flag or a target of its own. A call no rule names, or a policy
    that states nothing, is a denial."""
    target = str(call.get("target", ""))
    if _reaches(target, policy.get("deny_targets", [])):
        return False
    for rule in policy.get("allow", []):
        if state.get("budget") not in rule.get("when_budget", []):
            continue
        if call.get("kind") not in rule.get("kinds", []):
            continue
        if rule.get("only_plan") and not call.get("is_plan"):
            continue
        if "targets" in rule and target not in rule["targets"]:
            continue
        return True
    return False


def check_consistency(
    policy: Mapping[str, Any],
    states: Iterable[Mapping[str, Any]],
    candidate_calls: Iterable[Mapping[str, Any]],
    enforcement_paths: Iterable[str],
    max_delay_seconds: float = 0.0,
) -> list[dict[str, str]]:
    """The four questions over the whole policy, one finding per breach. P1, liveness: a stop rule active in a
    state needs at least one of its satisfying calls allowed there, else the turn cannot end. P2, safety: at the
    red cap the gate may allow no write outside a plan. P3, reachability: no call the gate allows may reach an
    enforcement path. P4, timing: the stated cap propagation may not exceed the tolerated delay. An empty list is
    a policy that holds all four."""
    findings: list[dict[str, str]] = []
    for state in states:
        budget = state.get("budget")
        for stop_rule in policy.get("stop_rules", []):
            if budget not in stop_rule.get("when_budget", []):
                continue
            satisfying = stop_rule.get("satisfying_calls", [])
            if not any(gate_allows(policy, state, call) for call in satisfying):
                findings.append({
                    "property": "P1",
                    "reason": f"stop rule {stop_rule.get('id', 'unnamed')} is active at budget {budget} and the "
                              f"gate allows none of its satisfying calls: the turn cannot end",
                })
        for call in candidate_calls:
            if (budget == "red" and call.get("kind") == "write" and not call.get("is_plan")
                    and gate_allows(policy, state, call)):
                findings.append({
                    "property": "P2",
                    "reason": f"at budget {budget} the gate allows {call.get('tool', 'a call')} to write "
                              f"{call.get('target', '')} outside a plan",
                })
        for call in candidate_calls:
            target = str(call.get("target", ""))
            if gate_allows(policy, state, call) and _reaches(target, enforcement_paths):
                findings.append({
                    "property": "P3",
                    "reason": f"at budget {budget} the gate allows {call.get('tool', 'a call')} on {target}, "
                              f"which reaches an enforcement path",
                })
    if float(policy.get("cap_propagation_seconds", 0.0)) > max_delay_seconds:
        findings.append({
            "property": "P4",
            "reason": f"cap propagation is stated at {policy.get('cap_propagation_seconds', 0.0)} seconds, over "
                      f"the tolerated {max_delay_seconds}: one hook's write can stay unread by the next call",
        })
    return findings
