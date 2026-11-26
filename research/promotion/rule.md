# The promotion rule of an exact method

The rule issue 7 asks for after its research step: when a candidate exact method takes the incumbent's place while
the plan is still running, what must hold first — held as a program with its test, `checks/promotion.py` stating the
rule and `checks/test_promotion.py` proving it. The research behind it is the same folder's
[review.md](review.md).

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

The standard already has the first half: a gap opens a task that builds a better method (S11), and an exact method,
not a model, does the assigning (S2). The half nothing held is the plan that is already running when the better
method lands — what the gain is measured over, how many tasks say so, and who refuses. The review reads the field's
answer to be one guarantee form: a candidate takes the incumbent's place only if the chance it fares worse falls under a
level the rule states, judged on the evidence the ledger has already gathered, while the incumbent stands wherever that
evidence is too thin.
This rule is that form as three small functions, each a refusal rather than a warning.

## The three functions

| Function | What it holds | What refuses |
|---|---|---|
| `paired_savings(incumbent, candidate)` | the shadow's record as one number per task: what the task cost the incumbent minus what it cost the candidate, the same task judged twice | unequal lengths, `ValueError` — a pair needs both halves |
| `promote(incumbent, candidate, margin, confidence_z, min_records)` | the judgement: at least `min_records` pairs, and the lower confidence bound of the mean saving — `mean - confidence_z * s / sqrt(n)`, with `s` the sample standard deviation over `n - 1` — at or above `margin` | no pairs; fewer than `min_records`; a lone pair, whose spread has nothing to divide by; a bound short of the margin — all `False`, and the incumbent keeps the method |
| `switch_pays(tasks_left, saved_per_task, build_cost)` | the break-even, before the build: `tasks_left` times `saved_per_task`, strictly greater than `build_cost` | a tie, since a method that only pays for itself buys nothing; and a plan with nothing left to save on |

One rule in the order the plan asks it: the break-even refuses to start the building job, the shadow measures while
the incumbent still does the work, and promotion refuses to move on thin evidence. The savings the bound runs on are
costs, so a negative saving is a task the candidate lost money on, and it counts. Nothing in the module moves a pin —
that is the lifecycle of an exact method, which decides on a call this rule has already answered.

## What it cannot hold

- It weighs cost per task and nothing else: a candidate better on anything but cost is judged elsewhere.
- The bound is the plain one over exactly the pairs it is handed, so pairs that are not independent mislead it as surely as a margin tuned after the fact.
- The margin, the confidence level and the minimum record are stated numbers, and arithmetic cannot tell a stated number from an earned one.

## Run it

```
python3 -m unittest discover -s checks -p test_promotion.py
```
