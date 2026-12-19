# Scope: the standard of an agentic setup and the checker that holds an implementation to it

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/86e14fe9a1a9877d6a87a2f8b4e8713f98724b5a/shapes/topic.md)

The first user is the maintainer of an implementation of an agentic setup, who must be able to ask whether it holds the eleven practices of the standard and get a program's answer, not an opinion.

| | What | Why |
|---|---|---|
| in | The standard: [standard.toml](standard.toml), eleven practices each with what it requires and its source | it is the source of truth the checker reads ([README](README.md)) |
| in | The instance checker: [checks/instance.py](checks/instance.py), failing on an unmapped practice, a missing file or a failing test | it is how an implementation is held to the standard |
| in | The research behind the practices, under [research/](research) | the README names it as one of the three parts |
| in | The checks that hold this repository to the family's shapes, and the unit tests of [checks/](checks) | the README's scope names them |
| in | The acceptance test: `python3 checks/acceptance.py`, which exits 0 when the standard is well formed, the unit tests pass and the checker accepts [the good fixture](checks/fixtures/instance-ok); `python3 checks/acceptance.py --instance checks/fixtures/instance-bad` exits 1 on [the negative fixture](checks/fixtures/instance-bad), which leaves a practice unmapped, names a missing file and carries a failing test | one command says whether the repository does its job, and fails when the checker lets a bad instance through |
| in | The Rattle oracle: [checks/rattle_check.py](checks/rattle_check.py), which builds one crate and answers pass or fail; its live tests run only where `RATTLE_ROOT` names a built checkout | a proof judged by a program is an acceptance test of practice S3 |
| out | Any implementation: its agents, tests and ledger | an implementation is its own repository ([README](README.md)) |
| out | Generated research output under `research/*/out/` | outside the checks' scope ([README](README.md)) |
| out | Whether a passing test proves a practice further than the test looks | the checker judges only what the map declares (checks/instance.py, last paragraph); unchecked |
| out | Naming a tool, a model or a path of one machine | the repository may become public ([README](README.md)) |

## See also

The [root](README.md); [workflow](workflow.md); [organisation](organisation.md).
