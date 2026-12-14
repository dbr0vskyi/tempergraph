---
task: n6b
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md, plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md, plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md, plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md]
---

# Plan: a base run counts as proof only when it ran a test and a test failed

## 0. Hand-off

- Triage note: `docs/tasks/n6b.triage.md`; hand-off: `docs/tasks/n6b.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/proving-tests-at-the-base.spec.md` (Purpose, PTB-B1 to PTB-B21), `plugins/temperspec-tgraph/docs/specs/repository-commands.spec.md` (RCM-B12 to RCM-B15), `plugins/temperspec-tgraph/docs/specs/judge-reading.spec.md` (JRD-B16, JRD-B17), `plugins/temperspec-tgraph/docs/specs/code.spec.md` (`ts-code-without`, `ts-code-empty`, `ts-code-spend`), `plugins/temperspec-tgraph/docs/specs/package-neutrality.spec.md` (PNT-B1). Discovery already wrote the three edited specs, so no phase edits a spec. The proving-tests spec holds between 29,500 and 30,300 characters (ASCII only, so the same in bytes): under the 30,720 budget, and no row adds to it.
- Code read: `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (`RAN_NOTHING`, `RAN_SOME`, `_ran_nothing`, `_compared`, `_run_commands`, `_names_file`, `_file_command`, `_unfinished`, `_base_runs`, `code_check`, `_result`, `review_check`), `traceability.py` (`test_file_command`, `python_path`), `verification.py` (the tally under `.tempergraph/verification/`), `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (`CommandRun`, `resolve_command`), the judge briefs `judges/code.md` and `judges/independent_review.md`, `changes/0.9.0.json`, `tempergraph.commands.json`, `tempergraph.regenerations.json` and the tests `test_proving_base_files.py`, `_verdicts.py`, `_unfinished.py`, `_reuse.py`, `test_code_base.py`, `test_repository_commands.py`, `test_judge_reading.py`.
- Extra files opened beyond the hand-off's list: `.claude/rules/temperspec/plan.rule.md` and `documents.rule.md` (the plan rules); `docs/plans/n6.plan.md` (the plan of the change this one follows, for its form and its verification commands); `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (VCG-B5, whether the start counts change: they do not); `plugins/temperspec-tgraph/README.md` (it says nothing of base runs of proving files, so it is not listed); `tempergraph.regenerations.json` (the outputs that get no row: the stamp, the authoring file and the diagram of the package, the installed rules and the templates; `changes/` is bookkeeping and gets a row as in n6).
- Why this design: the verdict, the command rule and the counted line all sit in the one block of `checks.py` that makes the base runs (`_base_runs`), so the change is in the package and the engine is asked for nothing (EWB-B6, EWB-B7). The declaration is read beside `test_file_commands` in `traceability.py`. The `Base proof:` line is made by the code check, shown in the code gate's evidence, and stored in the run's state folder beside the tally of starts (`verification.py`), because the engine keeps 20 facts of 200 characters and a line that names files can be longer; the review check reads that file and adds the line to its own evidence unchanged. The code check clears the file when it asks for no base run, so a line never outlives its check.
- Why complex: the rows touch more than 10 files and `checks.py` is large, and the tests drive real and scripted gate runs; the expand step writes the rows and the proof table. Phase 1 is heavy because of the many tests of the verdict matrix.
- Why the verification list names the package's `tests` folder: the tests that carry an id of PTB, RCM or JRD, the tests that glob the spec folder and the tests that name `checks.py`, `traceability.py`, `verification.py`, the briefs or the change note by path are all in that folder (VFL-AC1), so one command runs every one and leaves none out. The engine's `tests/test_workflow_packages.py` runs the same package tests, so it is not run again.

Settled from the hand-off's `Left to the plan`, the triage note's `Detail` rows and its uncertainties:

- U1: the key is `test_file_failures` as RCM-B15 states it; the reader takes the command's `test_file_commands` entry and gives its `exit_codes` and `pattern`; the pattern is read as a Python regular expression and searched in the run's recorded last lines (the engine keeps 40 lines, 8,000 characters, scrubbed). No existing field of `TestFileCommand` changes: `tests/test_repository_commands.py` compares its fields one by one and no test builds one. Covered by R2.
- U2 and G6 (owner answer c): an import error is `not verified` whatever its cause, so a module the change adds and an undeclared helper read alike; the reading of the three words is a regular expression of its own for base runs, and `RAN_NOTHING`, `RAN_SOME` and `_ran_nothing` stay as they are because `tests/test_base_failures.py` pins `_ran_nothing` false for a tail with `1 failed` and an `ImportError` line. Covered by R1 and R9.
- U3: with no declared reading an errored test with no failed test reads `not verified: nothing shows a test ran`; a run that exits 0 passes unless it ran no test, with no count of passed tests required. Covered by R1.
- U4: "a verification command failed" is any finding of `ts-code-verify` with status `fail` in that call: a command that exits non-zero, did not start or finish, was refused or was judged environmental. A command a person answered `proceed` for (status pass) and a preview's `maybe` findings do not count, so a preview whose command was only killed at its limit or left to the gate still asks for base runs. Covered by R8.
- U5: PTB-B9 applies only to a run that passes without the change; a run that ran no test is `not verified` for that reason whatever `python_path` holds, and the one-time sentence of PTB-B16 is evidence beside the verdict. Covered by R1 and R3.
- U6: a file is counted once by its verdict when a row with an empty `Guard` cell proves it; a file only guard rows prove is counted in none; a file with no command is counted `not verified`; a reused run is counted by the verdict it holds. The line reads `Base proof: <n> fail without the change, <n> pass, <n> not verified`, then, when a file is not verified, `: ` and each as `` `file` (reason) `` joined by `; ` in the order of the plan's files. Covered by R5.
- U7: no spec is edited by the plan (see the sizes above).
- A changed `test_file_failures` between two visits: the verdict is read from the stored run at each visit, so a reused run can read differently with no new process; this follows from R2 and PTB-B10 and needs no row of its own.
- The review reader: the open question is taken as the hand-off says, answer a. The review gate's judge is handed the line and told; the reader's inputs (IRV-B3 to IRV-B5) and the record of review independence are not touched, so no row names them. Covered by R6.
- The reach items `independent-review.spec.md` and the review-independence record are for that reason not edited; the `summary.py` spend record is fed by `_tally` as before and the skipped starts add nothing to it.
- The briefs carry the JRD-B17 statement with no spec id of a repository (PNT-B1), which `tests/test_package_neutrality.py` holds.
- The change note is one entry in `plugins/temperspec-tgraph/changes/0.9.0.json` (group `Plans`, a line of at most 25 words). The outcome revision, the stamp and the diagram are written by the regeneration; no row edits them, and `outcome.json` is not edited because the text of `ts-code-without` stays true.
- Existing tests that pin what changes, each to be listed in the code report with its reason: `tests/test_proving_base_reuse.py` (it reads the end of the evidence line, `run` and `reused`: the form of the evidence line), `tests/test_proving_base_verdicts.py` lines 41-46 and `tests/test_proving_base_unfinished.py` lines 65-67 (a non-zero base run now counts only when a test failed: the import case reports `not verified` and the fixture run needs a tail that shows a failed test), the `scripted` helper of `tests/test_proving_base_files.py` (it builds runs with an empty tail, so it takes an optional tail) and `tests/test_code_base.py` lines 194-196 (the count of base runs of a proving file when a verification command failed). `tests/test_verification_commands_run.py` lines 395-402 and `tests/test_repository_commands.py` lines 324-325 read the line by `in`, so they hold; no other test is changed.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A proving test file's base run is `fails without the change` only when it ran to its end, showed a test fail and neither ran no test nor ended at an import error; a run that ran no test (any exit code), one that ended at an import error and a non-zero run that showed no failed test are `not verified` with a fixed reason and fail nothing; a run that exits 0 and ran no test is not `passes without the change`; a pass keeps PTB-B4 and PTB-B9 | PTB-B4, PTB-B9, PTB-B13, PTB-B14, PTB-B19, PTB-B20, PTB-AC10, PTB-AC11 |
| R2 | AC 1 | A repository declares under `test_file_failures`, for a `test_file_commands` entry, the exit codes, a pattern or both that show a test fail (both must hold when both are given; an unreadable entry or one for an unlisted command declares nothing), the base-run verdict reads it, and where nothing is declared it uses the gate's own readings | RCM-B15, RCM-AC15, PTB-B19, PTB-B20 |
| R3 | AC 1 | The evidence line of each proving file that has a command says its declared command, the files laid over the base, its exit code (`none` when it did not start), whether tests ran and its verdict, holds no argument and no output text, keeps its start `` `file` at the base: run `` (also `reused`, `not run`), and a repository with no `python_path` is told once that a base run sees whatever source its command's environment gives it | PTB-B11, PTB-B16, PTB-B17, PTB-AC13 |
| R4 | AC 2 | The command of a proving file is the declared one when the repository declares one; a proof-table command is used only when every word after the declared runner it starts with is the file's own path (a lone `--` before it allowed), else no base run starts and the file is `not verified`, saying the plan's command carries an argument that is not the file | PTB-B3, PTB-B15, PTB-AC12 |
| R5 | AC 2 | One counted evidence line `Base proof:` gives the files that fail without the change, pass and are not verified, counting a file with no command as not verified, a file only a guard row proves in no count and a reused run by its verdict, and names each file not verified with its reason | PTB-B21, PTB-AC14 |
| R6 | AC 2 | The code gate's judge and the review gate's judge are handed the `Base proof:` line as the code check gave it, and neither is handed one when the code check asked for no base run, also after a trip back in which the code check ran again | JRD-B16, JRD-AC18 |
| R7 | AC 2 | The briefs of the two judges say that a `Base proof:` line is a fact of the check and not a `maybe` finding, that a file counted `not verified` has no base run showing it fails without the change and that a pass of `ts-code-without` does not show it, and name no spec, record or folder of a repository | JRD-B17, JRD-AC19, PNT-B1 |
| R8 | AC 3 | When a verification command of the plan fails in the code check, an environmental one included, no base run of a proving file starts and `ts-code-without` is not applicable with the reason that a verification command failed; a later visit whose commands exit 0 makes or reuses its base runs as PTB-B10 says, and a start already made stays in the spend record | PTB-B18, PTB-B10, PTB-AC15 |
| R9 | AC 4 | Everything else stays as built: the gate's comparison with the base, `ts-code-empty` and its readings, the guard rows, the not-applicable grades, `ts-code-without` as the one criterion that carries the findings and PTB-B1, B2, B5 to B8, B10 and B12; an existing test changes only when it pins the form of the evidence line or the count of base runs of a trip back, or the old reading of a non-zero run that AC 1 replaces, each listed with its reason in the code report | PTB-B1, PTB-B5, PTB-B6, PTB-B7, PTB-B8, PTB-B10, PTB-B12, PTB-AC1, PTB-AC5, PTB-AC6, PTB-AC8, PTB-AC9 |
| R10 | AC 1, AC 2, AC 3 | One change note entry of the group `Plans` says that a base run that ran no test is no proof, that a plan's command with an argument that is not the file is not verified, that the gate counts the proof in one line and that a failed verification command starts no base run | PTB-B13, PTB-B15, PTB-B18, PTB-B21 |

## 2. Phases

### Phase 1: The declaration, the verdict and the evidence of each base run

Goal: the package reads `test_file_failures` as RCM-B15 says, the base-run verdict of each proving file is `fails without the change`, `passes without the change` or `not verified` with a fixed reason as PTB-B13, PTB-B14, PTB-B19 and PTB-B20 say, and each file's evidence line holds the fields of PTB-B17 and the one-time sentence of PTB-B16, proved by tests of the reader, by fixture runs of the gate with real and scripted base runs, and by the existing tests that pin the old reading or the old form.
Weight: heavy (many-tests)

### Phase 2: The plan's command rule, the counted line and the skip after a failed verification command

Goal: a proof-table command that carries an argument beyond the file starts no base run and is `not verified`, the code check puts one `Base proof:` line in its evidence and stores it for the review check, and a failing verification command of the same check starts no base run and grades `ts-code-without` not applicable, proved by fixture runs of the gate both ways and by the one existing test that pins the base-run count.
Weight: medium

### Phase 3: The judges and the change note

Goal: the review check adds the stored `Base proof:` line to its evidence unchanged, the two judge briefs carry the JRD-B17 statement, and the change note says it, proved by fixture runs of the review check and by a test of the briefs.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests`
- `cd plugins/temperspec-tgraph && ruff check .`

## 4. Docs to update

- `plugins/temperspec-tgraph/judges/code.md`: the brief says nothing of the `Base proof:` line, that it is a fact of the check and not a `maybe`, or that a pass of `ts-code-without` does not show a `not verified` file fails without the change (JRD-B17)
- `plugins/temperspec-tgraph/judges/independent_review.md`: the brief says nothing of the `Base proof:` line in the check evidence or what it states (JRD-B17)
