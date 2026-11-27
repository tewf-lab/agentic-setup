# The scheduling rule of a pool of agents

The rule issue 4 asks for after its research step: which agent runs which task when each agent's chance of passing is
only estimated. It is held as a program with its test — `checks/schedule_method.py` states the rule and
`checks/test_schedule_method.py` proves it. The research behind it is the [review](review.md) in the same folder.

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

The plan has jobs, each with a class, and a pool of agents that differ in price and in reliability. The
[review](review.md) weighs the field's answer: the rates the assignment consumes come from few observations. The
estimator and the assignment cannot be separated, since a wrong rate sends the wrong agent. The review reads one
answer out of its sources: smooth the rate before it prices anything, hold a floor under quality, and report the pairs
the ledger already distrusts.

## The rule

Four functions, one per question, and a report beside them.

| Function | What it holds | What refuses |
|---|---|---|
| `p_pass(rows, job_class, agent_name)` | an agent's chance on a class as the Laplace rule of succession, passes plus one over attempts plus two, over the judged rows only | nothing: an unseen pair answers with the flat prior of one half, and a row the oracle never judged is no evidence |
| `expected_cost(rows, job_class, agent_dict)` | the mean money of a judged call for the pair, and where the ledger holds none, the agent's stated default | nothing: a pair nothing measured still carries a stated price |
| `cost_per_correct(rows, job_class, agent_dict, usd_per_hour=0.0)` | the money plus the time priced at the hourly rate, divided by the chance it passes — one number per pair | nothing: it divides by the smoothed chance, which never reaches zero |
| `assign_min_cost(tasks, agents, rows, quality_floor=0.0)` | each task's id to the cheapest capable agent, its class named by the agent and its chance at or above the floor, ties by handed order | a task no agent holds at that floor, `ValueError` — a task nobody can do is refused, not dropped |
| `detect_gaps(rows, pass_floor=0.5, min_attempts=5)` | the pairs whose judged attempts reach the minimum and whose plain rate falls under the floor, sorted by class then agent | nothing: too thin a ledger yields an empty list, not a verdict |

The rate is smoothed for pricing and left raw for the report. The assignment wants a stable number; the gap detector
wants the plain count of passes over attempts. The floor asks that an agent reaching the prior alone does not qualify
for a task the plan wants done well.

## What it cannot hold

- The rates are estimates from the rows handed in, so a thin ledger misleads the assignment as surely as a stale one.
- The costs are whatever the rows or the agents state, and arithmetic cannot tell a measured number from a guessed one.
- The quality floor and the minima are stated numbers; the rule cannot tell a threshold chosen after the fact from one
  set before it.
- It prices money and time, and nothing else: an agent better on anything but cost is judged elsewhere.
- Nothing here runs a task or spends a dollar — the planner acts on the answer.

## Run it

```
python3 -m unittest discover -s checks -p test_schedule_method.py
```
