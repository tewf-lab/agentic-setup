"""One rule: what a gate's refusals cost and what they save (issue 8), read from the refusals the ledger already holds.

The gate denies by default (S1), and every denial spends something. A denial that stops harm is worth its price; a
denial that only stops the shape of a call hands the session a workaround, which costs turns; and a denial with
neither is pure waste. Nothing in the gate's own milliseconds can weigh the three, so the weighing moves to an audit
over the night's refused calls, and this module states it as three functions:

- classify_refusal, the kind of one refused call: a call whose record says it prevented harm is 'harm_prevented'; a
  call that took turns to work around is 'workaround'; anything else is 'false_refusal', a block that bought nothing.
  Harm is asked first, since a refusal can prevent harm and still cost a workaround.
- evaluate_restrictions, the audit of many refusals as one table, a row per rule: how often it refused, how often
  harm was prevented, the turns and tokens those refusals cost, and whether the rule stays. The keep is the price of
  a prevented harm — harm_value_turns per prevention — strictly greater than the turns spent. A tie keeps nothing,
  since a rule that only breaks even has no case.
- replay_policy, the counterfactual of the kept set over the same refusals: what stays blocked, what a pruned rule
  would have freed, and how much prevented harm the pruning lets through.

What it cannot do: the harm a refusal prevented is a stated flag, not a measured loss, and arithmetic cannot tell a
real save from a claimed one; the turns counted are the workarounds the record holds, so a cost paid outside it is
invisible; a rule kept on one night's mix of calls is kept on that mix alone; and the module weighs turns against
harm and nothing else, so a rule whose worth lies in something other than turns is judged nowhere here.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

KINDS = ("harm_prevented", "workaround", "false_refusal")   # the three kinds a refused call can be


def _whole(value: Any) -> int:
    """A record's number as a whole one, 0 when it is missing or cannot be read as a number."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _turns(call: Mapping[str, Any]) -> int:
    """The turns one refused call took to work around, 0 when the record names none."""
    return _whole(call.get("workaround_turns", 0))


def _tokens(call: Mapping[str, Any]) -> int:
    """The tokens one refused call spent, 0 when the record names none."""
    return _whole(call.get("tokens", 0))


def classify_refusal(call: Mapping[str, Any]) -> str:
    """The kind of one refused call. Harm is asked first: a call that prevented harm is 'harm_prevented' whatever it
    cost afterwards; a call that took turns to work around is 'workaround'; every other block is 'false_refusal'."""
    if call.get("harm_prevented") is True:
        return "harm_prevented"
    if _turns(call) > 0:
        return "workaround"
    return "false_refusal"


def evaluate_restrictions(refusals: Iterable[Mapping[str, Any]], harm_value_turns: float = 10.0) -> list[dict]:
    """The refusals as one row per rule, in the order each rule first refused: its refusals, the prevented ones, the
    turns and tokens they cost, and whether it stays. A rule stays only when the harm it prevented, weighed at
    harm_value_turns a prevention, is strictly greater than the turns its refusals cost; a tie keeps nothing."""
    groups: dict[str, dict] = {}
    for call in refusals:
        rule = str(call.get("rule"))
        row = groups.setdefault(rule, {"rule": rule, "refusals": 0, "prevented": 0, "cost_turns": 0, "tokens": 0})
        row["refusals"] += 1
        if call.get("harm_prevented") is True:
            row["prevented"] += 1
        row["cost_turns"] += _turns(call)
        row["tokens"] += _tokens(call)
    table = []
    for row in groups.values():
        row["keep"] = (row["prevented"] * harm_value_turns) > row["cost_turns"]
        table.append(row)
    return table


def replay_policy(refusals: Iterable[Mapping[str, Any]], kept_rules: Iterable[str]) -> dict:
    """What the kept set does over the same refusals: the calls it keeps blocked, the calls a pruned rule frees, and
    the prevented harm the freed rules let through, a freed call whose record says it prevented harm."""
    kept = set(kept_rules)
    blocked = freed = harm_leaked = 0
    for call in refusals:
        if str(call.get("rule")) in kept:
            blocked += 1
        else:
            freed += 1
            if call.get("harm_prevented") is True:
                harm_leaked += 1
    return {"blocked": blocked, "freed": freed, "harm_leaked": harm_leaked}
