# Review: adopting a new exact method mid-plan — the research step of issue 7

A literature review in four steps — Frame, Literature review, State of the art, Position — on what [issue 7](https://github.com/tewf-lab/agentic-setup/issues/7) asks: when a better exact method is found, can the setup adopt it in the middle of a plan, enforced rather than advised, and should it restart? The two references the issue names are checked here — high-confidence policy improvement (Thomas et al. 2015) and SPIBB (Laroche et al. 2019) — one baseline is named, and every claim cites a page fetched for this review, academic and grey; the URLs are in [Sources](#sources), read 27 Nov. 2026. The acceptance is the research step's own program-run check on this file's form.

## Frame

Step 1: the question, the terms, the strands and the properties, before any source is weighed.

### The problem in one sentence

`standard.toml` requires of practice S2 (delegation) that "an exact method assigns each task to an agent from a matrix of agents and estimators fed by the oracles", and of S11 (improvement) that "the outcome of every task feeds the estimators and a gap detector, and a gap opens a task that creates or improves a role, a tool or the workflow itself" — so the standard already guarantees that a gap opens a task which *builds* a better method, and says nothing about the plan that is already running when the method lands. The question of issue 7: given a method that is better on paper, what must hold before the running plan is governed by it — how the gain is measured, over how many tasks, by what rule, with what kept — and none of it advice the next session is free to ignore.

The plan is mid-flight: tasks are open, tasks are done, and the ledger already holds a row per attempt with its agent, its outcome and its cost (S5). That ledger is the only instrument the decision has, which makes the setting exactly the one the two references were written for: a fixed record of what a baseline did, no way to re-run it, and a candidate that claims to be better.

### The terms, defined once

- **exact method**: "a proven algorithm with its tests: an assignment, a schedule, a check" (`workflow.md`) — the thing being replaced, and the thing doing the replacing.
- **baseline policy**: the method that collected the data — "the baseline policy used to collect the data" (Laroche et al. 2019); in this setup, the method that produced the ledger rows the decision will be read from. Also called the *behavioural* policy: "trajectories collected with another policy, called the behavioural policy" (Safe Policy Improvement with Soft Baseline Bootstrapping).
- **safe policy improvement (SPI)**: "train a policy that is guaranteed to perform at least as well as the baseline policy used to collect the data" (Laroche et al. 2019).
- **high confidence policy improvement**: the user "may select any performance lower-bound and confidence level and our algorithm will ensure that the probability that it returns a policy with performance below the lower bound is at most the specified confidence level" (Thomas et al. 2015) — high confidence with a space in the title, the same idea as the hyphenated high-confidence guarantee the issue asks for.
- **shadow**: the candidate runs beside the incumbent on the same live work, and its answers are not acted on — "mirrored as 'fire and forget', which means that the responses are discarded" (Istio).
- **margin**: the amount by which the candidate must beat the baseline before anything changes; the issue's own phrase is "beats the old by a set margin".
- **measured gain**: the number the ledger yields, cost per task of the shadow against cost per task of the incumbent over the same tasks — as against an asserted gain in a pull request's description.
- **break-even**: the switch rule the issue states, "(tasks left) × (cost saved per task, measured) > (cost to build and re-plan)", which it sources to the problem-framework break-even.
- **re-plan, keep what is done**: the remaining tasks are re-planned — replanned, not restarted — and the finished ones are never reopened.
- **promotion**: the act that makes the candidate the incumbent, by a rule, in code.
- **self-approval**: the candidate's own builder judging it; the issue's rule is "the job that builds a method cannot edit what judges it".

### What the field calls it

| The task | The field's name | Anchor |
|---|---|---|
| adopting a better method while the work runs | safe policy improvement, batch reinforcement learning | Laroche et al. 2019 |
| claiming a gain with a probability attached | high confidence policy improvement | Thomas et al. 2015 |
| running the new beside the old without acting | traffic mirroring, shadowing; a refactoring experiment | Istio 2026; Scientist 2026 |
| deciding when the change is worth its cost | break-even, the switching rule | issue 7 2026 |
| changing an interface without breaking its users | parallel change, expand and contract | Sato 2014 |
| swapping the engine with the service still up | upgrading an executable on the fly | nginx docs 2026 |
| falling back where the evidence is thin | bootstrapping with the baseline; falling back to the baseline | Laroche et al. 2019; Petrik et al. 2016 |
| nobody judging their own work | a principal no single individual can use | Saltzer and Schroeder 1975 |

### The strands, as sub-questions

1. When is "better" *known*, on the evidence a ledger holds? What does a high-confidence or safe improvement guarantee actually promise, what does it cost to compute, and what does it assume that a task-assignment program violates? (Thomas et al. 2015; Laroche et al. 2019; the SPIBB follow-ups)
2. What is a shadow for, what does it cost, and what can it never be allowed to touch? (Scientist; Istio)
3. When is switching worth it, and what does the switch keep? The break-even, the re-plan, the rollback, and the discipline of finishing. (Sato 2014; nginx docs 2026; Petrik et al. 2016)
4. Where does enforcement live — merged code against session state, a restart against no restart — and who is forbidden to judge the method they built? (nginx docs 2026; Saltzer and Schroeder 1975; `standard.toml` S2, S3, S9)

### The five properties, and which strand decides each

| Property | The kind of question it is | Decided by | Anchor |
|---|---|---|---|
| P1 enforced, not advised: the method in force is the code the program calls on every assignment, and a merged change is in force at the next run, no restart | where the rule lives | the assignment program's own load path | nginx docs 2026; S2 |
| P2 the gain is measured, not asserted: promotion follows a number the ledger produced, over k tasks, at a set margin | measurement | the shadow against the incumbent on the same tasks | Scientist 2026; issue 7 |
| P3 small samples do not promote: with k small, the rule falls back to the incumbent rather than gambling on noise | a statistical guarantee | the safe-improvement bound and its bootstrapping | Thomas et al. 2015; Laroche et al. 2019 |
| P4 what is done stays done: the switch re-plans the remaining tasks and never reopens the finished ones | an invariant of the change | expand, migrate, contract — and rollback that keeps the old | Sato 2014; nginx docs 2026 |
| P5 no self-approval: the job that builds the method cannot edit what judges it | separation of duty | a judge outside the builder's reach, already the standard's own S3 and S9 | Saltzer and Schroeder 1975; S3, S9 |

The shadow's cost is not a sixth property but the constraint on all five: the shadow plans tasks that still have to be planned, so its price is paid inside a run that is also paying the incumbent — the break-even of strand 3 has to count it.

## Literature review

Step 2: what each fetched source says here, examined strand by strand and quoted in its own words wherever the wording itself carries the evidence.

### Strand 1: what "better" means on a fixed record

Thomas et al. 2015 set the form the issue is asking for. The algorithm "provides probabilistic guarantees about the quality of each policy that it proposes, and which has no hyper-parameter that requires expert tuning", and the guarantee is exactly the promotion rule's shape: "the user may select any performance lower-bound and confidence level and our algorithm will ensure that the probability that it returns a policy with performance below the lower bound is at most the specified confidence level" ([PMLR](https://proceedings.mlr.press/v37/thomas15.html)). Two details matter for a plan mid-flight. It is a batch algorithm: the policy is proposed from a record, not from experiments run for the purpose. And it is incremental: "We then propose an incremental algorithm that executes our policy improvement algorithm repeatedly to generate multiple policy improvements" — improvement as a loop the setup can enter more than once per plan, which is the honest answer to "mid-plan" rather than a special case. The paper's own evidence is small-batch and empirical — "a simple 4 x 4 gridworld and the standard mountain car problem, as well as with a digital marketing application that uses real world data" — so the guarantee's form, not its numbers, is what transfers.

SPIBB is the same problem with the safety made structural. The setting is verbatim this setup's: "from a fixed dataset and without direct access to the true environment, train a policy that is guaranteed to perform at least as well as the baseline policy used to collect the data" ([Laroche et al. 2019](https://proceedings.mlr.press/v97/laroche19a.html), [arXiv](https://arxiv.org/abs/1712.06924); "accepted as a long oral at ICML2019"). Its idea is the one a promotion rule should steal: "inspired by the knows-what-it-knows paradigm: it bootstraps the trained policy with the baseline when the uncertainty is high". Where the record is thin, the trained policy does what the baseline did; where the record is dense, it improves. The mechanism is stated plainly by the follow-up: SPIBB's fix is to "reproduce the baseline policy in the uncertain state-action pairs, in order to control the variance on the trained policy performance" ([Simão et al.](https://arxiv.org/abs/1909.05236)). And the claim to care about is not only safety: "the superiority of SPIBB with respect to existing algorithms, not only in safety but also in mean performance" — caution did not cost performance.

Two refinements price the idea. The soft variant interpolates instead of switching: "Safe policy improvement (SPI) provides guarantees with high probability that the trained policy performs better than the behavioural policy" and the soft version bootstraps by degrees rather than by a hard rule ([Soft SPIBB](https://arxiv.org/abs/1907.05079)). And the robust-regret line moves the fallback from a rule to an objective: "minimizing the regret allows one to improve the baseline policy in states with accurate dynamics and seamlessly fall back to the baseline policy, otherwise" ([Petrik et al. 2016](https://arxiv.org/abs/1607.03842)) — improve where you know, do what the baseline did where you do not.

One gap the strand does not close: SPIBB assumes the baseline is a known policy, and the estimated-baseline paper removes exactly that assumption, which is this setup's condition — "data is collected under human supervision and the baseline remains unknown", and yet "We formally show safe policy improvement guarantees over the true baseline even without direct access to it" ([Simão et al.](https://arxiv.org/abs/1909.05236)). The method in force here is known as code but its *behaviour* on a task kind is only known as ledger rows, which is an estimate of a baseline, not the baseline.

### Strand 2: the shadow

The grey literature has the practice the issue calls "shadow first", and its first sentence is the definition: "Traffic mirroring, also called shadowing, is a powerful concept that allows feature teams to bring changes to production with as little risk as possible. Mirroring sends a copy of live traffic to a mirrored service. The mirrored traffic happens out of band of the critical request path for the primary service" ([Istio](https://istio.io/latest/docs/tasks/traffic-management/mirroring/)). Three properties of the mirror are load-bearing for a plan. It is real work, not a benchmark: the copy is of "live traffic". It is out of the critical path: "This route rule sends 100% of the traffic to `v1`" while the mirror runs beside it. And it is deaf: the mirrored requests are "fire and forget", the responses "discarded" — the shadow acts on nothing, which is what makes the next k tasks safe to shadow on. The fraction is a dial, not a constant: "You can use the `value` field under the `mirrorPercentage` field to mirror a fraction of the traffic, instead of mirroring all requests."

Scientist is the same pattern for code rather than services, and it is the strand's warning. Its experiments wrap a control and a candidate — `e.use { ... }` beside `e.try { ... }` — and publish match, mismatch and timing; but because "it's impossible to guarantee that it will run every time", the conclusion is blunt: "Scientist is only safe for wrapping methods that aren't changing data" ([Scientist](https://github.com/github/scientist)). Where writes happen, their practice is to duplicate them and compare at read time: "we've found it most useful to modify both the existing and new systems simultaneously anywhere writes happen, and verify the results at read time with `science`". The author of a method is told to plan for the end of the experiment — "it's always important to be able to turn your experiment off, lest it run amok" — and warned against running two candidates at once: "It's not usually a good idea to try more than one alternative simultaneously. Behavior isn't guaranteed to be isolated and reporting + visualization get quite a bit harder."

An assignment method is on the writing side of that line: its output is a decision, an agent assigned to a task, not a value to be compared. So the shadow here can only shadow the *planning* — compute the assignment the candidate would make, record it, act on the incumbent's — which is precisely the issue's "the new method plans beside the old one on the next k tasks without acting". The measured gain it yields is the cost and outcome of the tasks each would have assigned differently, a paired comparison on the same live tasks, which is a stronger design than two cohorts in two weeks.

### Strand 3: the switch, its price and what it keeps

The switching rule is economics, and it is stated in the issue as a break-even: switch when (tasks left) × (cost saved per task, measured) > (cost to build and re-plan). The terms are all available: tasks left is the open set of the graph (S6), cost saved per task is the shadow's paired measurement, and the cost to build is the ledger's record of what the building job spent. The inequality failing is a decision, not a disappointment: the better method stays on the shelf until the plan is large enough to pay for it, or until the next plan.

What the switch must keep is the older half of the literature. Parallel change — "also known as expand and contract" — breaks a backward-incompatible change into "three distinct phases: expand, migrate, and contract", so that "Existing clients will continue to consume the old version, and the new changes can be introduced incrementally without affecting them"; it "lowers the risk of change by allowing you to migrate clients and to test the new version incrementally", and during the migrate phase "a FeatureFlag can be used to control which version of the interface is used" ([Sato 2014](https://martinfowler.com/bliki/ParallelChange.html)). Applied here: expand is the shadow, migrate is promotion with the old method still callable, contract is deleting the old one — and Sato's warning is the discipline the rule needs: "if the contract phase is not executed you might end up in a worse state than you started, therefore you need discipline to finish the transition successfully."

The same pattern runs at the process level, with the rollback spelled out. nginx's "Upgrading Executable on the Fly" starts the new master beside the old one — "After that all worker processes (old and new ones) continue to accept requests" — and keeps the way back: "the old master process does not close its listen sockets, and it can be managed to start its worker processes again if needed", so if "the new executable file works unacceptably" the old one resumes and "the old master process will start its worker processes again automatically"; only "If upgrade was successful" is the old one retired, so "only new processes will stay" ([nginx docs](https://nginx.org/en/docs/control.html)). Promotion with the old method kept warm and a stated condition for retiring it is exactly P4's mechanism.

### Strand 4: where enforcement lives, and who may not judge

The issue's first rule is architectural: "a method is enforced when it is code the delegator runs on every call; a merged change is in force at the next run, no restart. Only what loads at session start needs one." The grey literature agrees that the boundary, not the intent, decides. nginx's reload makes the new configuration govern the next request without stopping the service: a HUP signal means "changing configuration... starting new worker processes with a new configuration, graceful shutdown of old worker processes", and the master "first checks the syntax validity, then tries to apply new configuration... If this fails, it rolls back changes and continues to work with old configuration" ([nginx docs](https://nginx.org/en/docs/control.html)). Validate, apply, roll back, keep serving — which is what "merged and in force at the next run" has to mean to be enforced rather than advised. Saltzer and Schroeder supply the older form of the same economy: a shared master copy exists because "If a newer, better math routine is written, upgrading the multiple copies requires effort proportional to the number of users" — the cost of adoption is the argument for having one place to adopt it in ([Saltzer and Schroeder 1975](https://web.mit.edu/Saltzer/www/publications/protection/Basic.html)).

No self-approval has a fifty-year-old shape too. The protection paper's committee principal is the rule in one sentence: "there might be an authorized principal that cannot be used by any single individual; all of the committee members must agree upon its use simultaneously" ([Saltzer and Schroeder 1975](https://web.mit.edu/Saltzer/www/publications/protection/Basic.html)). This standard already holds that form in S3 — "every task's result is judged by a test a program runs, never by the model that did the work" — and S9 re-runs the judgement on the server: "every task ends pushed, and the server's CI checks it again". The promotion rule inherits both: the method-building job's own correctness is judged by a test it cannot edit, and the promotion decision itself is a check run outside the job that would benefit from it.

## State of the art

Step 3: per strand, the best current method and its known limits.

### Strand 1: the guarantee

| Record | Holder | What it says | Grade |
|---|---|---|---|
| best evidence | Laroche et al. 2019 | "guaranteed to perform at least as well as the baseline policy used to collect the data"; bootstraps with the baseline "when the uncertainty is high"; safe *and* better in mean | strongest, and the closest to the setup's shape |
| the bound | Thomas et al. 2015 | a user-chosen lower bound and confidence level; "no hyper-parameter that requires expert tuning"; an incremental loop for repeated improvements | strongest; guarantees about policies, not programs |
| refinement | Soft SPIBB 2019 | guarantees "with high probability", bootstrapping by degrees instead of by a hard rule | useful when the margin should be graded |
| refinement | Petrik et al. 2016 | minimize regret against the baseline: improve where the model is accurate, "seamlessly fall back" otherwise | the fallback as an objective, not a rule |
| limit | Simão et al. 2020 | the baseline may be unknown and estimated from the data, with guarantees "even without direct access to it" | closes SPIBB's own gap; opens the estimator question |

The strand's answer: the transferable object is not an algorithm but a guarantee form — *promote only when the probability of being worse than the incumbent is below a stated level, computed from the record you already have, and fall back to the incumbent where the record is thin*. Nothing in the strand prices that computation for an assignment program, and nothing in it handles a baseline whose behaviour must itself be estimated from ledger rows.

### Strand 2: the shadow

| Record | Holder | What it says | Grade |
|---|---|---|---|
| best evidence | Istio 2026 | a copy of live traffic, out of the critical path, "fire and forget", with a percentage dial | the practice, for services |
| the warning | Scientist 2026 | "only safe for wrapping methods that aren't changing data"; duplicate the writes and compare at read time; one candidate at a time; be able to turn it off | the practice, for code — and its limit |
| limit | none found | no fetched source shadows a *decision* maker, where the output is an action rather than a value | the known bound |

The strand's answer: a shadow is a measurement instrument, not a trial deployment. It is safe exactly to the extent that its output is discarded — which is the issue's "without acting" — and it is the only design that yields a paired comparison on live tasks. Its cost is a second planning pass over k tasks, and that cost belongs in the break-even's right-hand side.

### Strand 3: the switch

| Record | Holder | What it says | Grade |
|---|---|---|---|
| best evidence | Sato 2014 | expand, migrate, contract; a flag during migrate; "discipline to finish the transition" | the pattern, documented as a refactoring strategy since 2006 |
| the rollback | nginx 2026 | upgrade on the fly, old and new serving together, the old one resumable automatically, retired only on success | the mechanism, at process level |
| the economics | issue 7 | (tasks left) × (cost saved per task, measured) > (cost to build and re-plan) | the family's own break-even, not yet priced by any fetched source |
| limit | none found | no fetched source gives the cost of re-planning a partially executed task graph | the known bound |

The strand's answer: the switch is a three-phase change with a rollback, not a merge. Expand by shadowing, migrate by a flag that the promotion rule flips, contract by deleting the old method — and count re-planning in the price, because the strand that would price it is missing.

### Strand 4: enforcement and separation

| Record | Holder | What it says | Grade |
|---|---|---|---|
| best evidence | nginx 2026 | validate, apply at the next request, roll back on failure, keep serving | the form of "no restart" |
| the principle | Saltzer and Schroeder 1975 | a principal no single individual can use; one master copy because copies cost effort to upgrade | 1975, and load-bearing |
| the standard's own | `standard.toml` S3, S9 | judged by a test a program runs, never by the model that did the work; pushed and checked again on the server | already required of every task |
| limit | none found | no fetched source addresses a session-length state that only a restart reloads | the known bound; the issue names it and leaves it to the implementation |

The strand's answer: enforcement is a property of where the code is loaded, and the only restart that can be required is for what genuinely loads once at session start. Separation of the builder from the judge is already the standard's own rule for every task; the promotion rule needs nothing new but to be held to it.

## Position

Step 4: what follows for the thing issue 7 names — adopting a new exact method mid-plan, enforced rather than advised — read as the specification of a promotion rule the assignment program runs.

**What it should apply.**

1. **Enforce by where it lives.** A method is in force when it is the code the assignment program calls on every task; a merged change is in force at the next run and nothing is restarted. Anything that can only be loaded at session start is named as such in the method's own file, and the rule says so rather than discovering it mid-plan. This is P1, and it is the difference between a rule and a recommendation.
2. **Gate the build on the break-even, before the build.** The rule states the inequality — (tasks left) × (cost saved per task, measured) > (cost to build and re-plan) — and refuses to start the building job while it fails. Tasks left comes from the graph (S6), the saved cost from the shadow, the build cost from the ledger (S5); a method that cannot pay for itself in the plan that wants it waits for a larger plan. This is the only honest answer to "should they restart": they should not even begin until the arithmetic says the plan can pay.
3. **Shadow first, on k live tasks, and discard the output.** The candidate plans the next k tasks beside the incumbent; the incumbent's assignments are acted on; the candidate's are recorded beside them. This is the mirror's "fire and forget" and Scientist's control-and-candidate, applied to a decision maker, and it is the only design that measures both methods on the same tasks. Its cost — a second planning pass over k tasks — is charged to the same break-even.
4. **Promote on a margin with a confidence attached, and fall back where the record is thin.** The promotion test is HCPI's form, not a vibe: promote only when the probability that the candidate is worse than the incumbent on cost per task is below a stated level, computed from the k paired records and the ledger's earlier rows; where a task kind has too few rows to say, the incumbent keeps it — SPIBB's bootstrapping, Petrik's "seamlessly fall back". The margin and the confidence level are named numbers in the rule's file, chosen the way HCPI's are: "no hyper-parameter that requires expert tuning" — a default, stated, not tuned per case.
5. **Re-plan the remainder, keep what is done, keep the old method warm.** Promotion re-plans the open tasks and never reopens a finished one; the old method stays callable rather than deleted, so a promotion that turns out wrong is a flag flipped back — the old master that "does not close its listen sockets" — and the contract step (deleting the old method) is a separate, later task with its own check. This is P4, and Sato's warning is its standing order: an unfinished transition is "a worse state than you started".
6. **Let no job judge its own method.** The test that judges the method-building job is outside its scope, and the promotion decision — the shadow comparison and the inequality — is computed by the program that runs the plan, not by the job that built the candidate. S3 already requires the first half for every task; S9 re-runs it on the server; the committee principal is the shape: a decision "that cannot be used by any single individual".

**What it should leave out.**

- **A running policy engine for the margin.** The guarantee is arithmetic over ledger rows; a service in front of every assignment adds a hop and a failure mode to a decision that must be made in a few lines. Keep what travels: the threshold, the confidence level and the inequality as data in the rule's file, checked in CI like any other configuration.
- **Two candidates at once.** Scientist's warning is direct — "Behavior isn't guaranteed to be isolated and reporting + visualization get quite a bit harder" — and a plan cannot attribute a saved cost to either of two shadows. One candidate per plan; the next candidate shadows the new incumbent.
- **Graded promotion.** Soft bootstrapping interpolates between two policies; an assignment is a choice, and a task goes to one agent. The graded idea survives only as the record's weight — task kinds with many rows move first, thin kinds stay with the incumbent until their rows say otherwise.
- **Learning the method in place.** Nothing in the rule trains anything: the candidate arrives built and tested (it is an exact method, "a proven algorithm with its tests"), the shadow measures, the rule decides. The reinforcement-learning literature is used here for its guarantee form, not its optimizers.

**Named baseline:** B1, *merge and move on* — the new method is merged into the code the assignment program already calls, so it is in force at the next run with no restart, and the only evidence of gain is the ledger read afterwards, by whoever thinks to read it. That is what a session does today when it finds a better method, and it is the field's default too: the route rule edited from `v1` to `v2` in one step, weight 100 moved in one commit, the mirroring stage skipped. The promotion rule earns its keep only by what it adds to B1 at the same cost per assignment — the shadow over k tasks (a paired measurement instead of an anecdote), the margin with a confidence level instead of an assertion (P3), the break-even before the build instead of regret after it, the re-plan that keeps finished work and keeps the old method warm (P4), and a judge the builder cannot edit (P5).

## Sources

Fetched 27 Nov. 2026; quoted text is verbatim from the page cited.

| Holder | URL | Kind |
|---|---|---|
| Thomas, Theocharous and Ghavamzadeh 2015, High Confidence Policy Improvement | https://proceedings.mlr.press/v37/thomas15.html | academic (ICML, PMLR 37:2380–2388) |
| Thomas et al. 2015, the paper | http://proceedings.mlr.press/v37/thomas15.pdf | academic |
| Laroche, Trichelair and Tachet des Combes 2019, Safe Policy Improvement with Baseline Bootstrapping | https://proceedings.mlr.press/v97/laroche19a.html | academic (ICML, PMLR 97:3652–3661) |
| Laroche et al. 2019, the preprint | https://arxiv.org/abs/1712.06924 | academic ("accepted as a long oral at ICML2019") |
| Laroche et al., the SPIBB code | https://github.com/RomainLaroche/SPIBB | grey, code |
| Simão, Laroche and Tachet des Combes, Safe Policy Improvement with an Estimated Baseline Policy | https://arxiv.org/abs/1909.05236 | academic (AAMAS 2020) |
| Petrik, Chow and Ghavamzadeh 2016, Safe Policy Improvement by Minimizing Robust Baseline Regret | https://arxiv.org/abs/1607.03842 | academic |
| Safe Policy Improvement with Soft Baseline Bootstrapping | https://arxiv.org/abs/1907.05079 | academic |
| GitHub, Scientist (README) | https://github.com/github/scientist | grey, the refactoring-experiment tool |
| Istio, Mirroring | https://istio.io/latest/docs/tasks/traffic-management/mirroring/ | grey, service-mesh documentation |
| nginx, Controlling nginx | https://nginx.org/en/docs/control.html | grey, server documentation |
| Sato 2014, Parallel Change | https://martinfowler.com/bliki/ParallelChange.html | grey |
| Saltzer and Schroeder 1975, the protection of information | https://web.mit.edu/Saltzer/www/publications/protection/Basic.html | academic |
| agentic-setup, issue 7 | https://github.com/tewf-lab/agentic-setup/issues/7 | grey, the issue under review |
