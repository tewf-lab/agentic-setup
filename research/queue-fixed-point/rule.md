# The queue worked to a fixed point

The method issue 1 asks for: the session's work comes from a queue the program builds, never from a list written
into the prompt. It is held as a program with its test — `checks/worklist.py` states the method,
`checks/test_worklist.py` proves it. The research behind it is the same folder's [review](review/frame.md).

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

The baseline's run was told what to work by a list written into its prompt, and the enumeration was the bottleneck:
new work waited for the next prompt. The field's form is the worklist algorithm — take an item, propagate what the
working changed, rebuild, repeat (Kildall 1973). The stop is the fixed point — the state a rebuild leaves as it
found it (Cousot & Cousot 1977). The review's limit carries over: the classic results need a fixed equation set, and
a register that gains items while worked is not one. So the method holds two stops — the fixed point, and a cap of
steps when the work creates faster than the seat closes it. The measure is coverage: what the run closed over what
it faced, the backlog it started with plus what the work created (Zhu, Hall & May 1997).

## The four parts

| Part | What it holds | What it refuses |
|---|---|---|
| `build_queue(sources)` | the queue read straight off the registers: every item not closed, not waiting, not blocked, with every dependency closed, ordered by priority then id | a dependency no register holds closed keeps the item off the queue, and an id already queued is queued once |
| `at_fixed_point(sources)` | the stop state: a rebuild offers nothing the seat can act on | nothing — open work the seat cannot act on does not hold the run |
| `coverage(done_count, open_at_start, created_count)` | what the run closed over what it faced | None when nothing was faced: a ratio needs a denominator |
| `work_to_fixed_point(sources, step_fn, max_steps=100)` | the loop: work the first item, count what the step created, file what it left unfiled, rebuild | the cap, reported as `stopped_by: "cap"`, when the steps are spent with work still actionable |

The step owns the work: it closes what it finishes and returns what it created, so the registers stay the one source
of truth. The loop trusts them: it records what it worked, in order, and reports coverage over the backlog it faced
plus what the work created. A blocked item stays open and holds nothing: the run reaches the fixed point with it
still waiting, and the measure shows the gap.

## What it cannot hold

- The queue orders only what a register states: a register that says "done" wrongly has the queue's trust, and nothing here audits it.
- Termination is bought, not proved: no result carries to a backlog that grows while it is worked, so the cap is what bounds a run.
- Coverage counts what the registers state, so work finished outside them — created, closed, never filed — is invisible to the measure.
- One seat, one item at a time: the loop is the single linear run, and every ordering beyond priority and id is out of scope.

## Run it

```
python3 -m unittest discover -s checks -p test_worklist.py
```

The five tests run the method over the registers of issue 1's fixture. The queue comes out in priority order, with
blocked and done work left off. A dependent joins once its prerequisite is closed. One run converges over the work
its own working created; another is stopped by the cap. The measure itself is checked on numbers.
