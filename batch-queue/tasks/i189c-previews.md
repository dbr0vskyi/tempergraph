A check preview does not start a command that this thread's records say will not finish inside it, tells the session so without blaming its change, and leaves that command to the gate, which runs it once (issue: #189)

Slice 3 of #189, drafted first on the owner's decision of 2026-12-01 (recorded on #189): the preview slice comes before the suite-reuse request `r3-suite-reuse.md`. Owner decisions of 2026-11-26 on the issue that this slice builds on: the engine calls a command heavy from recorded durations, with a threshold an operator can set; after a deferred failure the repair is a short prompt of its own session kind (not in this slice). Area: the engine (`plugins/tempergraph`), stated without any workflow and proved with engine fixtures (a declared script that sleeps stands in for the long command; no test waits longer than a few seconds), and one criterion for the package `plugins/temperspec-tgraph`, whose code step uses the preview.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner. Decision record `a-step-previews-its-own-check-in-the-attempt` (proposed) says the preview runs the unit's own check: criteria 2 and 3 make the preview leave out a command of that check in two stated cases, and discovery says whether the record needs a changed line.

## Measured, trunk at `b02c34c8`, 2026-12-01

46 thread logs of one workflow on one 4-core machine, 2026-11-25 to 12-01; engine paths under `plugins/tempergraph/engine/src/tempergraph`.

What a preview is and who starts it:

- A step that declares `self_check: true` on a unit whose gate has a check is granted one command, `tempergraph self-check <ticket>` (CHK-B17, `run/selfcheck.py`). The model starts it from inside its own session, at most `self_check_limit` times an attempt (default 3). The command runs the unit's whole check in the check worker with `preview = true`: every command the check starts, and a failing one once more at the base. It prints the result and the findings, writes no verdict and spends no budget; finished command runs are stored for reuse; one `self_check` record per call holds the result, the finding counts and the duration. The gate's own check always runs after the session.
- 167 previews are recorded, all at one unit (the step that builds the change). 46 took under 300 s, 64 took 300 to 1,790 s (median 1,138 s), and 57 in 20 runs ended at the check's limit of 1,800 s.

Why a preview reaches the limit:

- The preview has the check's one deadline for all its commands (`run/checks.py:156`; the limit is the gate's `check_timeout_s`, 1,800 s here). The longest command it starts, a full test suite, took 648 to 1,780 s when it finished (median 1,372 s, p90 1,700 s; 14 of 51 passes over 1,500 s) and 36 to 43 minutes when another run worked on the machine. 50 of the 57 previews at the limit ran while another thread had a session active; so did 54 of the 64 long previews that finished.
- A preview at the limit tells the session its change failed: all 57 printed the result FAIL, with 1 to 10 failing findings. No line said that a command did not finish.
- What came next: another preview that also ended at the limit, 19 times; another preview that finished, 6; the gate's check, which also ended at the limit, 21; the gate's check under the limit, failing 4 and passing 3; nothing further, 4. By attempt: 11 attempts held 2 or 3 previews at the limit.
- Time: 28.5 hours inside the 57 previews at the limit, in which the session waited and learned nothing; 50.2 hours inside all previews. Of the 90 checks that ended at the limit (57 previews, 26 code-gate checks, 7 outcome checks), 57 are previews; of the 72.4 hours the three checks held in the 29 runs with a full suite, 46 are previews. Full-suite starts per visit of the step: 2.8.
- Money is small: the wait is not paid in tokens.

How it relates to the live change `i189b` (slice 2, spec `killed-commands` on its branch):

- `i189b` records a command killed at its limit as a row (`outcome: killed`, `limit_s`, `duration_s`) wherever it was killed, the preview included. At a gate the kill then pauses the run with the reason `command_killed`, and `retry` runs the command alone.
- For a kill in a preview `i189b` leaves the row and changes nothing else (KIL-B17 on its branch): no pause, no run alone, and the preview prints the check's findings as today. With `i189b` alone the 57 previews would have left 57 rows and cost the same 28.5 hours.
- This slice reads those rows: a killed row and the `limit_s` and `duration_s` of finished rows are the recorded facts that say a command will not finish inside a preview. The gate's handling of a kill, which `i189b` builds, is what catches a command this slice leaves to the gate.

## Acceptance criteria

1. Engine. A command that a preview ends at its limit, or cannot start for lack of time, is reported by that preview as not finished: its declared prefix and folder (no argument text), the seconds it was given, the seconds it ran, and the duration of the last finished run of the same command this thread recorded, or that none is recorded. The preview's result does not present that command as a failure of the change; every other finding is printed as today.
2. Engine. A command that a preview of this visit ended at its limit is not started again by a later preview of the same visit: the later preview reports it as left to the gate, with the facts of criterion 1, and runs the rest of the check.
3. Engine. A preview does not start a command that the thread's records call heavy: its last recorded run was killed at a limit, or its last finished run took more than a set share of the seconds a preview can give it. The share is a setting an operator can change, with a default and its provenance; a command with no record is started as today. The preview reports each such command as left to the gate with the recorded figure that decided it.
4. Engine. The gate's own check after the session starts every command a preview left to the gate, once, under the gate's rules for a command (reuse, the limit, and what a kill does there). No command is left out of the gate's check because a preview left it out.
5. Engine. The fixed prompt section that names the preview command says, in words that name no workflow, what "left to the gate" means for the session: it does not wait for that command and does not call the preview again for it, and a failure of that command comes back after the session as the gate's finding.
6. Engine. The `self_check` record of a call holds, beside what it holds today, the number of commands run, reused, ended at the limit and left to the gate, so that previews at the limit are counted from records and not from durations.
7. Engine fixtures with declared scripts that sleep prove: a command ended at the limit in a first preview is not started by a second preview of the same visit and is started once by the gate; a command whose recorded finished run is over the share is not started by a preview and is started once by the gate; a command with no record is started by the preview; the printed lines and the record of criteria 1 and 6.
8. Package. The code step's prompt, its report value for "the tests passed" and the code gate's criteria that speak of commands run through the preview (`ts-code-once`, `ts-code-ran`) hold for a command the preview left to the gate: the session ends without it, the gate runs it, and its failure reaches the next attempt as the gate's finding. A fixture run of the package with a declared slow script proves one start of that command in the visit.
9. The engine behaviours are stated in an engine spec without naming a workflow, the package behaviour in the package's specs, each within its budget; each new test carries the id of the spec criterion it proves; the engine suite, `ruff check src tests`, `mypy` and the package's tests pass. Versions follow the repository's version rules with one change note per changed plugin (`CONTRIBUTING.md`, Versions).

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: engine `docs/specs/check-contract-and-command-runs.spec.md` (CHK-B7, CHK-B12, CHK-B13, CHK-B16, CHK-B17; 2 bytes under its budget, so the behaviours go to the spec `i189b` adds, 21,331 of 30,720 bytes on its branch, or a new one), `prompt-rendering.spec.md` (PRM-B14), `engine-workflow-boundary.spec.md`, decision records `a-step-previews-its-own-check-in-the-attempt` and `a-stored-command-run-is-keyed-on-the-trees-content`; package `docs/specs/code.spec.md` (`ts-code-once`, `ts-code-reuse`, `ts-code-ran`, `ts-code-verify`). Discovery may choose otherwise and says why.

- `ctx.run` in a preview looks up the command's last row of the thread's `command_runs.jsonl` (the rows `i189b` extends) before it starts it; a killed row, or a finished `duration_s` over `share × seconds left`, returns a result marked `left_to_gate` without a start.
- A check's finding for such a result takes a status of its own (not `fail`), so the preview's counts and its result word do not say FAIL for it; the package's check maps a `left_to_gate` run to that status.
- The setting: a run setting beside `self_check_limit`, for example `self_check_defer_share`, default 0.8 (the share `i189b` names for its later warning).
- Criterion 2 needs no row lookup across visits: the ticket of the attempt already notes each call.
- The record: `self_check` gains `commands: {run, reused, killed, left_to_gate}`.
- The repair prompt as its own session kind (owner decision 6 of 2026-11-26) stays a later slice: a gate failure after a deferred command is a normal retry here.

What it costs: a session no longer sees a heavy command's result before it ends, so a real failure of that command costs one retry session of the step (median 0.18 USD in the history above) where a finished preview would have shown it in the same session. In the history, 55 full suites finished in a preview and 23 of them failed.

## Out of scope

- A time limit per command, paths outside the reuse key, reuse of a base run across units, the outcome gate: `r3-suite-reuse.md`.
- What `i189b` builds: the killed row, the pause reason, the run alone on `retry`.
- A limit derived from recorded durations for the gate, heavy slots per machine, a session continued by id after an engine-run command, the repair prompt as its own session kind.
- The value of `self_check_limit` and of `check_timeout_s`.
- What the improvement loop makes of the new counts.

## Later slices

- The repair prompt as its own session kind after a failure of a command left to the gate.
- The heavy threshold fitted from the durations recorded across threads of one machine.

Likely files: engine `run/checks.py`, `run/check_worker.py`, `run/selfcheck.py`, `run/commands.py`, `render/prompt.py`, `settings.py`, `contracts.py`, one spec, engine tests; package `prompts/code.md`, `workflow/temperspec/checks.py`, `docs/specs/code.spec.md`, `outcome.json`, package tests; version files and change notes of both plugins.

Order: after `i189b` has merged (it reads the rows that run starts to keep and edits the same engine files); before `r3-suite-reuse.md`. Alone among engine runs that edit `run/checks.py` or `run/nodes.py` (`i197b`, `i206b`, `i211a`, `i256`, `i300`, `i303`); the package part not beside `i83b`, `i83c`, `r2-quick-limits.md`, `r5-quick-escalation.md`, `i203b` (`checks.py`, `outcome.json`, `prompts/code.md`). Expected lane: full.

Measure after, against the figures above: previews ended at the limit (57 of 167); hours inside previews at the limit (28.5); a preview at the limit followed by another at the limit (19); full-suite starts per visit of the step (2.8, target 1); retry sessions of the step after a failure of a command left to the gate (new).
