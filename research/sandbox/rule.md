# The scope rule of a task sandbox

The rule issue 9 asks for after its research step: a task's brief read as the scope a launcher consumes, a task's own
stage checked before any work starts, and the confinement a record claims checked from outside. It sits as a program
beside its test: `checks/sandbox_verify.py` carries the rule, `checks/test_sandbox_verify.py` proves it. Behind it is
this folder's [review](review.md).

**Shape:** [topic](https://github.com/Tewf/reader-ergonomics-topic/blob/3c40231e4f5427de0379d6cbc80d76e6c8f56c43/shapes/topic.md)

## The question

The standard already asks that a task's changes stay inside the scope it declared. That scope lives in the brief as
prose: paths to edit, paths never to touch, a scratch folder, and whether the network is open. Nothing turned the prose
into a set a program can read. Nothing said, before work began, which stage a task still owed. And nothing checked,
afterwards, that the confinement applied matched the confinement declared.

The [review](review.md) weighs the field's answer in three parts. A brief's path list is a capability list, so the
sandbox runs on handed authority rather than inherited authority. A record of the applied confinement is the
certificate a cheap checker re-derives elsewhere. A missing stage refused at the door costs less than one found after
the work. This rule is those three parts as three functions. Each function is a refusal and not a warning.

## The three functions

| Function | What it holds | What refuses |
|---|---|---|
| `compile_brief_scope(brief_text)` | the brief's own words as a scope: the spans under "Edit only" and "Never touch", the scratch folder, and the network flag | nothing, by construction. A brief that states nothing compiles to no edit path and a closed network, the default that fails closed |
| `workflow_guidance(task_dir, work_root)` | the one stage a task folder is missing, named, or the empty string when the task is ready | a missing `brief.md` first; then a review a build, design or experiment task owes; then a `## Checks` section holding no command |
| `verify_confinement_record(spec, record)` | the record re-derived against the scope: one mismatched path, one error string | a writable path outside the edit set and the scratch folder; a never-touch path left unmasked; a network the brief never declared |

The order the guidance asks its questions in matters. The brief comes first, since nothing else can be judged without
it. The review comes next, satisfied two ways: by the task's own `review.md`, or by a `review.md` in the folder of a
slug the task depends on. The check comes last, since a task nothing can judge makes no work. Any other kind, or a
brief that owes none of these, reads as ready. Readiness is the empty string.

The verifier answers per path, never as one verdict. A record that widens one mount is named for that mount alone.
Never-touch paths absent from the masked set are each named once, in the brief's order. This is the proof-carrying
half: someone who did not run the sandboxed process can still check what the record claims.

## What it cannot hold

- Paths are compared as written, so a brief naming a folder and a record naming a file under it are judged apart.
- The guidance reads the brief as text, so a stage written in a form this parser does not know stays invisible to it.
- The record is taken as stated, since a checker cannot tell an applied confinement from a written one.
- A kind outside the three that owe a review is waived here, so a stage owed by another reading of a kind is missed.
- Nothing here runs a command or builds a sandbox: the launcher does that, and this rule reads only what it left.

## Run it

```
python3 -m unittest discover -s checks -p test_sandbox_verify.py
```
