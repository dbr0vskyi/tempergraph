A verification command that passed at the code gate is not started again at the outcome gate when only the run's notes changed since, generated files are in place before it runs, and each command a check starts has a time limit of its own (issue: #189)

Ready (2026-12-01): the two open questions are taken by default, see the end; the owner may overrule. Owner decision of 2026-12-01 (recorded on #189): a check may name paths that do not count for the reuse key; this widens decision record `a-stored-command-run-is-keyed-on-the-trees-content`, and the record is amended in the same change (criterion 1). The preview slice of #189 is drafted first and runs before this request: `i189c-previews.md`.

It follows the live run on #189 slice 2 (`i189b.md`: a killed command is recorded and run alone after a person's `retry`) and must not start before that run has merged: it edits the same engine files and takes the limit that `i189b` lists under later slices. It also serves #83 (the lane's full-suite rule stays in `i83c.md`), #312 (a run must not weaken its own verification) and #313 point 2. Area: the engine (`plugins/tempergraph`), stated without any workflow, and the package `plugins/temperspec-tgraph`, which uses it. Two slices are natural, engine first; one run may take both if its plan holds them apart.

If a criterion conflicts with an accepted decision record or spec, stop and ask the owner.

Measured, trunk at `b02c34c8` (44 finished threads of 2026-11-25 to 12-01 on one 4-core machine; 168 hours of run time; engine paths under `plugins/tempergraph/engine/src/tempergraph`, package paths under `plugins/temperspec-tgraph`):

- Finished full-suite commands started by a check: 84 in 30.9 hours, 33 with a failing exit. By place: 55 in the code step's check preview (20.05 h), 4 there at the base (1.31 h), 9 at the code gate (3.35 h), 5 there at the base (2.07 h), 11 at the outcome gate (4.13 h). A finished pass took 648 to 1,780 s, median 1,372 s; 14 of 51 passes took over 1,500 s.
- Commands ended at the limit leave no row. Checks that ran to their limit of 1,800 s: 57 previews in 20 runs, 26 code-gate checks in 15 runs, 7 outcome checks in 6 runs. Time inside the three checks: previews 50.0 h, code gate 18.1 h, outcome gate 9.0 h; in the 29 runs whose plan lists a full suite, 72.4 h, 43% of all run time. Those runs had 55 code visits and about 156 full-suite starts: 2.8 per visit.
- One limit covers a whole check: `run` gives a command the smaller of its own limit and what is left of the check's deadline (`run/checks.py:156`); the gate's limit is fixed at 1,800 s in the package (`workflow/temperspec/__init__.py:301`) and is no setting. In thread `temperspec/i306a` two commands used 609 s of the outcome check and the suite, which had passed in 1,568 s and 1,445 s, was killed after about 1,190 s.
- The reuse key holds every tracked or unignored file of the workspace outside the state root (`run/checks.py:254-275`; CHK-B13; decision record `a-stored-command-run-is-keyed-on-the-trees-content`). Between the code gate's pass and the outcome check the regeneration unit writes generated files and the review writes notes under `docs/tasks/`. Of the 29 outcome checks of those runs, 20 started the suite again (8.2 h). Of the 16 repeats with a recorded code-gate pass before them, 5 followed a change to notes alone, 9 a change to notes and declared generated files alone, 2 a change to other files.
- Generated files cannot be left out of a key: the suite tests them. In `temperspec/i306a` 3 tests of the package stamps failed at the code gate because the regeneration unit runs after it (#313): 1 retry, 47 minutes, 2 suite runs.
- After a kill at the outcome gate the run went back to the expand step 3 times and to the plan step once, and paused twice. In `temperspec/i306a` the expand step then removed the suite from the plan's list and the next outcome check passed in 27 s (#312).
- A run at the base is keyed on the unit and the visit (CHK-B20), so the outcome gate starts the base comparison again.
- Money is not the cost: code retries after a failed verification were 16 sessions and 4.79 USD in all.

## Acceptance criteria

1. Engine. A check that asks for a stored result may name workspace paths that are no part of the question "has the tree changed"; a stored run is then returned when every other file is as it was. The stored row and the run log's check record state which paths were left out. With no path named the behaviour is today's, byte for byte. An engine fixture proves a hit after a change under a named path, a miss after a change elsewhere, and the record's content. Decision record `a-stored-command-run-is-keyed-on-the-trees-content` is amended in this change to say that a caller may name paths left out of the key, what the stored row then states, and that the default is the whole tree; the spec line that cites the record agrees with it.
2. Engine. Each command a check starts has a time limit of its own: the seconds one command uses are not taken from the next. A check may still be bounded as a whole for its own work. An engine fixture with declared scripts that sleep proves that two commands, each within its limit and together over the old single limit, both finish, and that one over its own limit is ended as today (and, once `i189b` has landed, recorded as it says).
3. Engine. A result recorded at the run's base commit by one unit's check is returned to another unit's check of the same thread that asks for the same command at the same base. A fixture proves it.
4. Engine. The run log records, for each check, the commands it asked for: a count, a digest of the list, and for each command whether it was run, reused or killed. No argument text is recorded beyond what the log holds today. A fixture proves two checks with different lists give different digests.
5. Package. In a run whose only changes after the code gate's pass are the run's own notes, the outcome gate starts no verification command that the code gate finished: its evidence names each as reused. A fixture run with a declared slow script proves 0 starts at the outcome gate, and 1 start when a code file changed in between.
6. Package. The paths the package leaves out of the question are fixed in the package's own source and are the run's notes only. They are read from no file of the workspace, no plan and no note, and a test fails if a generated file, a spec, a test or a code path is among them.
7. Package. Generated files a repository declares are renewed before the code gate's verification commands read the tree, so the tree those commands pass on is the tree the outcome gate sees. A fixture run whose change makes a declared regeneration due passes the code gate's commands on the first attempt, with no session writing a generated file, and the outcome gate reuses them.
8. Package. The outcome gate fails `ts-verify` when the list of verification commands it is given is not the list the code gate last passed (a command removed or narrowed), naming the command; the failure pauses for a person and is never sent to a step that can edit the list. A fixture run that shortens its plan's list after a trip back proves it.
9. Package. A verification command that did not finish at a gate is never reported as caused by the change and never sends the run back to a planning step.
10. The engine behaviours are stated in an engine spec without naming a workflow, the package behaviours in the package's specs, each within its budget; each new test carries the id of the spec criterion it proves; the engine suite, `ruff check src tests`, `mypy` and the package's tests pass. Versions follow the repository's version rules with one change note per changed plugin (`CONTRIBUTING.md`, Versions).

Generated files: stamps, `authoring.json`, the diagram and the outcome revision are renewed by the regeneration step or by the operator at merge; version numbers and change-note ids are assigned at merge. No criterion depends on a step running a command outside `tempergraph.commands.json`.

## Proposed design (not binding)

Checked: engine `docs/specs/check-contract-and-command-runs.spec.md` (CHK-B10, CHK-B12, CHK-B13, CHK-B16, CHK-B17, CHK-B20; 2 bytes under its budget, so new behaviours go to the spec `i189b` adds or a new one), decision records `a-stored-command-run-is-keyed-on-the-trees-content` and `a-step-previews-its-own-check-in-the-attempt`, `script-units-and-hybrid-steps.spec.md` (SCR-B9: the script cache already hashes the tree with paths excluded, `run/scriptcache.py:62`), `engine-workflow-boundary.spec.md`; package `docs/specs/code.spec.md` (`ts-code-verify`, `ts-code-reuse`, `ts-code-ran`), `outcome-gate.spec.md` (OGT-B16), `overview.spec.md` (`ts-verify`), `regeneration.spec.md` (RGN-B1, RGN-B13). Discovery may choose otherwise and says why.

- `run(cmd, reuse=True, apart=[...])`: the named paths are skipped when the tree part of the key is made; the row gains the list. The tree-content record is amended in place (the owner accepted the widening), not replaced.
- `Gate(command_timeout_s=...)` beside `check_timeout_s`; `run` uses it as the default limit of a command. The limit from recorded durations stays a later slice.
- `base_reuse_key` without unit and visit.
- The check record gains `commands: {count, digest, run, reused, killed}`.
- Package: `_run_commands` passes the notes folder (`docs/tasks/`, already outside the lane's measure, `checks.py:1682`); the regeneration pass is called before the code gate's commands (an `after` script of the code step, or the first act of the code check outside a preview) and the unit after the gate then finds nothing due; the code check stores its list digest as a value the outcome check compares.

Not proposed, with the reason: a key on paths a command declares it reads (the suite reads the whole tree, and a wrong declaration gives a wrong pass); a key that leaves generated files out (the suite tests them); proof of the code-gate run plus tests chosen for files changed since (needs a file-to-test map, and saves the same hours as criteria 5 and 7).

## Out of scope

- The check preview inside the code session: 57 previews at the limit and 46 hours. That is request `i189c-previews.md`, which runs before this one.
- Which command a quick-lane run must carry (`i83c.md`); the quick lane's limits (`r2-quick-limits.md`).
- What `i189b.md` builds: the killed row, the pause reason, the run alone on `retry`.
- A limit derived from recorded durations; slots per machine; results shared between threads.
- The rule that a plan's list may not shrink at the expand step (#312 point 1): criterion 8 guards the gate only.

## Later slices

- The command list compared at the expand and plan checks, so the shrink is refused where it is made.

Likely files: engine `run/checks.py`, `run/check_worker.py`, `run/commands.py`, `run/nodes.py`, `contracts.py`, `api.py`, one spec, one decision record, engine tests; package `workflow/temperspec/__init__.py`, `workflow/temperspec/checks.py`, `workflow/temperspec/routing.py`, `workflow/temperspec/regeneration.py`, `outcome.json`, four specs, package tests; version files and change notes of both plugins.

Order: after `i189b` has merged and after `i189c-previews.md` (same engine files), and alone among engine runs that edit `run/checks.py` or `run/nodes.py` (`i197b`, `i206b`, `i211a`, `i256`, `i300`, `i303`). The package slice not beside `i83b`, `i83c`, `r2-quick-limits.md`, `r5-quick-escalation.md`, `i203b` (`checks.py`, `outcome.json`). Expected lane: full.

Measure after, against the figures above: full-suite starts per code visit (2.8); outcome checks that start a suite (20 of 29); checks ended at the limit (90); hours inside the three checks (72.4 of 168); pauses of the outcome gate for an environmental failure (5); trips back after a kill (4). Expected from criteria 5 and 7: 14 to 16 of the 20 outcome repeats gone, about 6 hours of 168; from criterion 2: the 7 outcome kills and most of the 26 code-gate kills end as results.

Trial without code: none by a setting (the gate's limit is fixed in the package). The replay above (16 outcome repeats classed by what changed) is the trial of criteria 5 and 7.

Taken by default on 2026-12-01 (the owner did not answer; the owner may overrule):

1. Regeneration runs before the code gate's commands (criterion 7), not after as today.
2. The time limit is per command (criterion 2), a fixed number for now; a limit from recorded durations stays a later slice.
