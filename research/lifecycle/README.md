# The lifecycle of an exact method

The specification issue 5 asks for: how an exact method is born, pinned, bumped and refused — held as a program
with its test, `checks/lifecycle.py` stating the lifecycle and `checks/test_lifecycle.py` proving it.

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

[workflow.md](../../workflow.md) answers for an exact method with "its proof, or its tests as the oracle", and the
standard makes one the engine of delegation (S2) and of a role (S10). What nothing says yet is what happens when
the method changes: who may rewrite the algorithm under the name that did the work, and how a change becomes the
method the work runs on. The field pins what it re-runs: pre-commit turns away a branch that can move and caches against the
tag or SHA it resolved instead, and Lake writes the revisions it settled on out "to `lake-manifest.json` to
enable reproducibility" (both fetched for [research/sandbox](../sandbox/review.md)). An
exact method takes the same property one step further: the pinned artifact carries its own oracle, so the pin
moves only through it.

## The lifecycle

Five events, each held by a rule and guarded by a refusal. `checks/lifecycle.py` states them in code; the test
runs each one over a fixture method, an assignment in the delegation sense of S2 — each task to the cheapest
agent, fixed by the bump.

| Event | What holds | What refuses |
|---|---|---|
| record (the birth) | a method is born at version 1: a body, the algorithm as a callable, with the cases that judge it — its oracle | a first version that is not 1; a body that is not a callable; no cases |
| record (the next) | a new version above every recorded one, its own oracle with it; recording is publishing a candidate, never a judgement | the refused replacement: a number at or below the highest recorded, even with a body that passes its own oracle — a recorded version is immutable |
| pin | the consumer's first pin on one recorded version, the one that did the work, named only when that version's own cases all hold, replayed then | pinning again — the pin moves by bump alone; naming a version that is not recorded |
| bump | the pin's only move: to the newest recorded version above it whose own cases all hold | a failing bump — refused with the version and the case that failed, the pin where it was; nothing recorded above the pin |
| replace | not a step | always: a different algorithm arrives as a new version, which the bump decides, or as a new method under a new name with its own lifecycle |

The oracle is replayed at every step that would move the pin, never remembered: a judgement that cheap is re-run
rather than trusted — the split [research/sandbox](../sandbox/review.md) takes from proof-carrying code, the
producer records and a small checker replays. A version that fails its own oracle stays recorded, never pinned:
recording publishes a candidate, the pin is the proof.

## What it cannot hold

- The oracle is equality on a body's return, `body(*args) == expected`: an oracle that needs more than equality writes its cases in its own terms first.
- The cases run in this process, with no timeout: a body that never returns stops the lifecycle with it.
- The oracle judges only what its cases look at, so a passing bump is proven no further than its cases.
- One pin per method: a second consumer holds its own registry, since a pin is one consumer's proof, not a shared one.
- No rollback: the pin climbs with the versions. A pin that must go down is a judgement about the work, which the lifecycle does not make.

## Run it

```
python3 -m unittest discover -s checks -p test_lifecycle.py
```

The five events of the issue, in order, over the fixture method: the fixture method is born and pinned, a failing
bump is refused with the pin where it was, a passing bump moves the pin, and a replacement — a recorded version
written over, even one that passes its own oracle — is refused.
