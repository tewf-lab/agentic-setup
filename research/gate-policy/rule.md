# The consistency check of a gate's policy

The checker issue 2 asks for after its review: one that reads the gate, the cap and the stop check as one policy,
not rule by rule. It is held as a program with its test: `checks/policy_check.py` states the check,
`checks/test_policy_check.py` proves it. The research behind it is the [review](review/frame.md) in the same folder.

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

Each rule was already tested alone, and on the night of 25 Nov. 2026 both suites were green while the setup stood
still. The cap had closed every read; the stop check still demanded one before hand-over; the turn asked again, was
denied again, and could not end. A second fault sat beside the first: a new cap stayed unread by the gate for up to
ten minutes.

The field's answer, weighed in the [review](review/state-of-the-art.md), is that per-rule tests cannot compose. The
questions that catch such faults are asked over the whole policy set, before the policy is loaded. The per-call
decision stays in the gate, at milliseconds; the analysis moves to CI, where seconds cost nothing. This check is the
second half of that split: four questions, each answered as a finding.

## The check

Two functions. `gate_allows` restates the gate's own decision, so the analyzer asks its questions of exactly what
the gate would do. `check_consistency` asks the four questions over every state, call and stop rule it is handed;
every breach is a finding with a reason.

| Function | What it holds | What refuses |
|---|---|---|
| `gate_allows(policy, state, call)` | the gate's decision for one call: denied when the target reaches a denied path — the same path, or one under it — else allowed only where a rule names this budget, this kind and, where the rule asks, the plan flag or a target of its own | a call no rule names, and anything the policy forgot to state — fail closed, denial is the default |
| `check_consistency(policy, states, calls, enforcement_paths, max_delay_seconds)` | the four questions below over the whole policy, one finding per breach | nothing, when the policy holds all four — the empty list the sound fixture returns |

| Property | The question it asks | The fault it answers to |
|---|---|---|
| P1 | in any state, does each stop rule active there keep at least one call the gate allows, else the turn cannot end | the deadlock: at the cap every read was closed while a stop rule still demanded one before hand-over |
| P2 | at the red cap, does the gate allow any write outside a plan | a small edit let through while the cap held |
| P3 | does any allowed call, in any command form given, reach an enforcement path — the same file or one under it | the gate's own files, editable through a form the per-rule tests never fed it |
| P4 | is the stated cap propagation within the delay the setup tolerates | the stale cap: a budget recorded, the gate reading the old one for up to ten minutes |

The reasons name the stop rule, the call or the number at fault, so a finding can be acted on without re-deriving
it. Nothing here decides a call at run time: the gate keeps that, in its milliseconds, and this analyzer runs in CI
before a session loads the policy.

## What it cannot hold

- The states and calls are given, not discovered: a command form nobody listed is invisible to all four questions.
- P3 reaches only through the same prefix the gate parses, so a form outside that model reaches an enforcement file unjudged.
- P4 compares two stated numbers, and arithmetic cannot tell a stated number from a measured one.
- The analysis reads the policy as written, not the processes around it: the order the hooks run in is modeled, never observed.
- The review's fifth property, every way of writing counted, is not decidable in general and stays with the sandbox's bound.

## Run it

```
python3 -m unittest discover -s checks -p test_policy_check.py
```

The four breakages sit as fixtures in the test, one per property. Each is caught alone, and the sound policy passes
beside it: the deadlock, the non-plan write at the cap, the reach into an enforcement file, the ten-minute cap.
