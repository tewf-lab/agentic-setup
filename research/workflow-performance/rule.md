# The refusal cost rule of a gate

The rule issue 8 asks for after its audit: which of a gate's refusals earn their keep. It is held as a program with
its test. `checks/refusal_cost.py` states the rule, and `checks/test_refusal_cost.py` proves it. The study of the
same folder, `research/workflow-performance/README.md`, measures the ledger the refusals are read from.

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

The gate denies by default (S1), and every denial carries a price. Some denials stop a real harm. Some only stop the
shape of a call, and the session spends turns around the block. Others buy nothing at all. The gate decides in
milliseconds. It cannot weigh those three kinds against each other. So the weighing runs afterwards, over one
night of refused calls, and says which rules still deserve a place.

The field's answer, weighed in the same folder's study, is this: a refusal is worth its cost only when what it
prevents outweighs what it spends. This rule holds that weighing as three functions. One reads a single call. One
totals many calls into a table. One replays a pruned policy.

## The rule

| Function | What it holds | What refuses |
|---|---|---|
| `classify_refusal(call)` | the kind of one refused call | nothing — the kind is read, never guessed |
| `evaluate_restrictions(refusals, harm_value_turns=10.0)` | one row per rule, with its counts, its cost and `keep` | any rule whose prevented harm does not exceed its turns; a tie keeps nothing |
| `replay_policy(refusals, kept_rules)` | the counterfactual of the kept set: `blocked`, `freed`, `harm_leaked` | nothing — it replays, and does not judge again |

A call whose record says harm was prevented is `harm_prevented`. A call that took at least one turn to work around
is `workaround`. Any other block is `false_refusal`. Harm comes first, since a refusal can prevent a harm and still
cost a workaround later. The `keep` column weighs prevented harm at `harm_value_turns` a prevention. A rule stays
only when that value is strictly greater than its turns. A tie is pruned: a rule that only breaks even has made no
case. Nothing here edits a rule. The gate's policy is set elsewhere, and this audit only tells it which rules pay.

## What it cannot hold

- The prevented harm is a flag a record states. It is never a loss a session measured, so arithmetic cannot tell a real save from a claimed one.
- The turns counted are the workarounds the record holds. Any price paid outside that field is invisible to the total.
- A rule kept on one night of calls is kept on that mix alone. Another night may prune another set.
- The audit weighs turns against harm and nothing else. A rule whose worth lies elsewhere is judged nowhere here.

## Run it

```
python3 -m unittest discover -s checks -p test_refusal_cost.py
```

The test's fixture night holds 48 refused calls. Two rules keep their place: the private-folder block and the glob
block. Five harmless rules are pruned. That frees 38 of the calls and leaks no prevented harm.
