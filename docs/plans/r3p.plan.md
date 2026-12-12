---
task: r3p
complexity: complex
status: planned
specs: [plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md, plugins/temperspec-tgraph/docs/specs/regeneration.spec.md, plugins/temperspec-tgraph/docs/specs/regeneration-failures.spec.md, plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md, plugins/temperspec-tgraph/docs/specs/code.spec.md, plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md, plugins/temperspec-tgraph/docs/specs/independent-review.spec.md]
---

# Plan: the last gate reuses what the code gate passed, and refuses another command list

## 0. Hand-off

- Triage note: `docs/tasks/r3p.triage.md`
- Hand-off: `docs/tasks/r3p.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/verification-commands.spec.md` (whole), `plugins/temperspec-tgraph/docs/specs/regeneration.spec.md` (Purpose, Does not own, RGN-B1, RGN-B21 and their criteria), `plugins/temperspec-tgraph/docs/specs/regeneration-failures.spec.md` (RGF-B6, RGF-AC6), `plugins/temperspec-tgraph/docs/specs/outcome-gate.spec.md` (OGT-B13 to OGT-B17, OGT-AC24), `plugins/temperspec-tgraph/docs/specs/code.spec.md` (package facts `ts-code-reuse`, `ts-code-rerun`, `ts-code-ran`), `plugins/temperspec-tgraph/docs/specs/pull-request-description.spec.md` (PRD-B11, PRD-AC11). The specs hold no open question the design depends on, and no spec contradicts another.
- Extra files opened, for what the reading list does not answer: `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (the signature of `ctx.run` with `leave_out`, and the fields of the check context, whose `facts` hold the other units' facts), `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (what a script's context and a gate's check context are given), `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (`commit_step` names its commit from the context's `unit`), `plugins/temperspec-tgraph/tests/test_side_by_side_runs.py` (lines 466-478, the test of the 20 facts), `plugins/temperspec-tgraph/README.md` (line 25), `tempergraph.commands.json` (the declared commands), `docs/plans/q6b.plan.md` (the form of a complex plan).
- Why this design: one new module of the package, `workflow/temperspec/verification.py`, holds the five note paths, the list digest and the tally of starts and seconds, so `checks.py` only calls it. The commands move before the code gate as an `after` script of the code step, placed after the step's own commit, because a gate with a judge cannot go back by itself and no unit can stand between a step's session and its gate (hand-off U3); the unit keeps its name, kind, place, gate and routing. No engine change is asked of the engine (EWB-B6, EWB-B7).
- Open question of the hand-off, U7: the plan takes option a (the pull request description states the starts and seconds, from the outcome check's facts) until the owner answers.
- Left to the plan, settled (each line of the hand-off's `Left to the plan`):
  - U8, the words of the failure: `ts-verify` fails with one finding for each differing command that names it and says `added` or `removed`; the finding is environmental, so the outcome check pauses with kind `escalation` and names it first (OGT-B13, OGT-B15). R6 covers it.
  - The unit's call: the `after` script runs the pass and writes the report marked as not yet judged; the unit's call marks it judged and starts no command. A report already judged, or none, makes the call run the pass itself, so a `retry` at the unit's pause runs the regenerations again and a direct call of the unit (the existing tests) behaves as it does today. R4 covers it.
  - The commit of the pass is made through a view of the context whose `unit` is `regeneration`, so its subject still names the regeneration and RGN-B13, RGN-B17, RGN-B18 and JRD-B1 hold at the first visit. R4 covers it.
  - A failed or refused pass: the workspace is put back as today, the code gate runs on the tree as the code step left it and fails nothing for it, and the unit judges afterwards (RGF-B1, RGF-B7, RGF-B8). R5 covers it.
  - The session's preview runs before the pass, so for a change that makes a regeneration due the gate starts each command once after the preview and the last gate none; no requirement, since no spec states a saving there. R9 covers the case where nothing is due.
  - Where the code gate keeps its list: facts of the code check, `verified-digest` (a digest of the set of whole command texts) and `verified-<n>` for up to 19 commands, each a digest of the command's whole text and the command clipped to 170 characters. The comparison reads digests, so a long command is never clipped into a false match. A thread whose code gate recorded no such facts has no list to differ from, and nothing is compared. R6 covers it.
  - Where the tally lives: `.tempergraph/verification/tally.json` in the workspace, one row added by `_run_commands` for each started process (as `record_time` does for the matrix); the outcome check puts `verification-starts` and `verification-seconds` first in its facts and `_gap_facts` keeps at most 18 keys, so the 20 facts the engine keeps hold both. R7 covers it.
  - Tests that pin the moment or the order: the tests of the units' order stay true because the unit stays after `code` (`tests/test_code_mode.py`, `tests/test_independent_review.py`, `tests/test_quick_lane_runs.py`); the tests of the regeneration unit's failures stay as they are (`tests/test_regeneration.py`, `tests/test_regeneration_run.py`), their pass numbers being the same. Each existing assertion that has to change is listed with its reason in the code report; the expand step names it.
  - A repository with no triage note recorded: the notes' folder is `docs/tasks`, as `_preview_handoff` does. A plan or quick note that lists no command: the existing finding stays. Two visits of the outcome gate: the tally counts the whole run each time. None needs a row of its own.
  - U2 of the triage (a thread on the older order): the engine's rule, stated in `thread-package-content.spec.md`; no row.
  - `outcome.json`: no row. The `ts-verify` text and check method stay true; VCG-B4 and OGT-B13 state the list comparison, and a change there would need an outcome revision entry that no criterion asks for.
- Why `complex`: phase 1 is heavy (large-context). Its rows read and change `checks.py` (3,069 lines: `_run_commands`, `_verify`, `_compared`, `code_check`, `phase_check`, `outcome_check`, `_gap_facts`) and the engine's check context, and the tests that pin its facts; phase 2 changes `checks.py` again beside `__init__.py` and `regeneration.py`. A `simple` plan would also hold more than 12 rows and name more than 10 files.
- New test files the expand step creates: `plugins/temperspec-tgraph/tests/test_verification_commands.py` (the note list, the comparison, the tally, the evidence) and `plugins/temperspec-tgraph/tests/test_verification_commands_run.py` (fixture runs with a declared script that counts its starts, on each arm and in the quick lane).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1, AC 2 | The paths a gate leaves out of the question whether the tree changed are the run's five notes, named by the task id in the folder of the triage note, fixed in the package's source and read from no file, plan, note or setting of the run; a package test fails for a list that holds another path or can match a file outside the five | VCG-B1, VCG-AC1 |
| R2 | AC 1 | The code gate and the outcome gate ask for each verification command with that list left out, so the outcome gate starts no process for a command the code gate ran when only the run's notes changed, and starts it once when a source, test or spec file changed | VCG-B2, VCG-AC2, ts-code-reuse, ts-code-rerun |
| R3 | AC 1, AC 5 | The outcome check's evidence names each command `reused`, `run` or `not run`, and its record holds the state and the paths left out | VCG-B3, VCG-AC3, ts-code-ran |
| R4 | AC 3 | The due regenerations run after the code step's session and commit before the code gate starts its first command, once on the arm that builds the plan one phase at a time; the regeneration unit keeps its place, name, gate and routing, judges the pass that ran, starts no command when it has one, runs the pass again at a retry, and its commit subject still names the regeneration | RGN-B1, RGN-B21, RGN-AC1, RGN-AC21, RGF-B6, RGF-AC6 |
| R5 | AC 3 | A regeneration that fails or is refused has the records and the route the regeneration specs state: the workspace is put back, the code gate reads the tree as left, and the unit sends the run back or pauses; the existing tests of those behaviours pass | RGN-B12, RGF-B1, RGF-B7, RGF-B8, RGF-AC7, RGF-AC8 |
| R6 | AC 4 | The code check records the list of commands it passed; the outcome check fails `ts-verify` when its list differs, as a set of whole command texts, from that list, naming each command as added or removed, and the run pauses with kind `escalation` and goes to no step | VCG-B4, VCG-AC4, OGT-B13, OGT-AC24 |
| R7 | AC 5 | The starts and the seconds of the run's verification commands are recorded when a command starts, a base-commit start counted and an answer from an earlier run counted none, and the outcome check's facts `verification-starts` and `verification-seconds` state them | VCG-B5, VCG-AC5 |
| R8 | AC 5 | The pull request description has one line starting `Verification commands:` with the two figures when the last outcome result holds them, and none otherwise | PRD-B11, PRD-AC11 |
| R9 | AC 5 | A repository that declares no regeneration, and a run in the quick lane, start the same verification commands as before, a command the code gate passed excepted | VCG-B2, VCG-AC2, RGN-B8, RGN-AC8, RGN-B21, RGN-AC21 |

## 2. Phases

### Phase 1: The notes left out, the evidence, the list and the tally

Goal: both gates ask for every verification command with the five notes left out, the outcome gate starts no process for a command the code gate passed on a tree that differs in no more than those notes, its evidence names each command, a changed list of commands pauses the run, and the starts and seconds are recorded as facts of the outcome check.
Weight: heavy (large-context)

### Phase 2: The regenerations before the code gate

Goal: a due regeneration runs and commits between the code step's session and its gate, the regeneration unit judges that pass after the gate with its place and routing unchanged, and the first attempt of the code gate passes on the tree the last gate sees.
Weight: medium

### Phase 3: The description line, the prompt, the README and the change note

Goal: the pull request description states the starts and seconds, and the code prompt, the package README and the 0.9.0 change notes say what the package now does.
Weight: light

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_temperspec.py tests/test_regeneration.py tests/test_regeneration_records.py tests/test_outcome_pause.py tests/test_outcome_pause_run.py tests/test_code_base.py tests/test_package_neutrality.py`
- `cd plugins/temperspec-tgraph && python -m pytest tests/test_verification_commands.py tests/test_verification_commands_run.py tests/test_regeneration_run.py tests/test_independent_review.py tests/test_code_mode.py tests/test_quick_lane_runs.py tests/test_gate_criteria.py tests/test_side_by_side_runs.py tests/test_package_facts.py`
- `cd plugins/temperspec-tgraph && ruff check .`

## 4. Docs to update

- `plugins/temperspec-tgraph/prompts/code.md`: line 17 says the unit after the code step runs the declared commands; they now run after the code step's session and before its gate, and the unit judges the pass
- `plugins/temperspec-tgraph/README.md`: the regeneration row (line 25) says the commands run after the code step
- `plugins/temperspec-tgraph/changes/0.9.0.json`: gains one note, with a human `line` of at most 25 words and a `group`, for the reuse at the last gate, the regenerations before the code gate, the list comparison and the starts and seconds
