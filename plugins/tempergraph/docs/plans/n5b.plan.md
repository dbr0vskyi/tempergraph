---
task: n5b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/command-run-overlay.spec.md, plugins/tempergraph/docs/specs/command-run-reuse.spec.md]
---

# Plan: a base run reads nothing of the live workspace, and a run that did not start is not a failure

## 0. Hand-off

- Triage note: `plugins/tempergraph/docs/tasks/n5b.triage.md`; hand-off: `plugins/tempergraph/docs/tasks/n5b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/command-run-overlay.spec.md` (CRO-B1 to CRO-B9), `plugins/tempergraph/docs/specs/command-run-reuse.spec.md` (CRR-B5 to CRR-B11), `plugins/tempergraph/docs/specs/command-run-environment.spec.md` (CRE-B4: no spec says a refused run stays out of the check's runs)
- Records read: `plugins/tempergraph/docs/adr/a-run-at-the-base-is-refused-when-its-environment-reaches-the-workspace.adr.md`, `plugins/tempergraph/docs/adr/a-check-may-lay-named-workspace-files-over-the-base-checkout.adr.md`
- Extra files opened beyond the reading list, and why: `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` (line 324, `commands` is copied whole, so a `reason` reaches the detail unchanged); `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 1470-1490, the script rule); `tempergraph.regenerations.json` (the change-note folder is bookkeeping, nothing regenerates a file this plan names); the tests named in this section, to find what pins the changed behaviour.
- Why this design: the engine already holds one place where every call is decided (`CheckContext.run` and `_run_at_base_here` in `run/checks.py`) and one result type (`CommandRun` in `run/commands.py`). The not-run states get one closed `reason` set on the run, copied into the record entry by `command_entries`; refusals are added to the check's runs so they appear in `commands`. The environment test reads only the value of the engine's `PYTHONPATH`, as the new record decides.
- Complexity: `complex`. The files the rows will name are the two source files, the 0.12.0 change notes (about 95 KB), and six test files, which together pass 200,000 bytes. The expand step writes the rows and the proof table.

How each line of the hand-off's `Left to the plan` and the triage note's `Detail` row U5 is settled:

- U5, "byte for byte as before, cache folders included": the CRO-AC8 fixture takes a snapshot of every path of the workspace (bytes and executable bit, `.git` and any `__pycache__` included) before and after each refused call and compares them. Covered by R1. A route the engine does not read (CRO-B9) is not asked to leave the workspace unchanged, since the spec states it as a limit; R2 asks only that the call starts and is not marked.
- The last sentence of criterion 2 (a check that tests the exit code alone): `exit_code` of a not-run stays none (CRR-AC9, and existing tests assert it), so a check that tests `exit_code == 0` alone cannot be protected by the result type, and no spec makes the gate read a FAIL with a not-run as environmental; this plan adds no such rule. The fixture proves what the specs state (R6): a check that asks `ran_and_failed` of a refused call, a command that did not start and a killed command gets no, and a gate whose check returns `MAYBE` for them takes the route NDC-B2 and NDC-B3 already state, with each of them an entry of `commands`. The generated check in `plugins/tempergraph/engine/src/tempergraph/author/scaffold.py` (lines 141-146) is not changed: its text is no behaviour of a spec here. If the owner wants that rule, it is a new issue.
- Criterion 1's installed-pointer fixture: only the `PYTHONPATH` fixture is a must-fail of CRO-B8 (R1); the pointer fixture (a `.pth` file in a folder the command adds with `site.addsitedir`) and the fixture with another variable prove CRO-AC9 (R2).
- Which reason when several apply, and the order: the call is checked in this order, and the first cause is the reason: the command text (CHK-B11), `overlay needs at_base`, the count of distinct paths, each path in sorted order (NUL byte, a component over 255 bytes, first component `.git`, then the existing checks of CRO-B2 in their order), the total size, the python path, and for `at_base=True` the environment, all before any key, stored result, checkout or process; then the cases of CHK-B19. Covered by R5, R7, R8 and R1.
- Another letter case of `.git`, a total length over the system's limit and any other `OSError` or `ValueError` from a lookup: CRO-B6 names the exact first component `.git`, so another letter case is not refused by that reason; a lookup that raises `OSError` or `ValueError` for a path with no NUL byte and short components reads `overlay path names no file`, since the workspace holds no file the engine can read there (CRO-B2). Covered by R7.
- A `PYTHONPATH` entry that is empty, holds `~`, names a folder that does not exist, or a context with no main checkout: an empty entry and a relative or `~` entry are not refused (CRO-B8 refuses an entry that names a place inside); an absolute entry that names a folder that does not exist inside the workspace is refused as naming a place there; with no main checkout only the workspace is compared. Covered by R1.
- The entry of a refused command text: `prefix` empty, `cwd` none, argument list the clipped text, reason `command refused` (CRR-B8, CRR-B10). Covered by R3 and R5; the digest rule CRR-B7 is unchanged.
- A refused call during the preview: listed in `commands` like any other, and the preview's own counts keep their four words (CRR-B9 second scenario, LTG-B7); `command_counts` is not changed. Covered by R3 and R9.
- A script command (`run_command` in `run/nodes.py`, lines 1473-1489): a missing program is flagged `not_started` and keeps `error` in `extra`, so the rule that fails the attempt hard reads `finished` and `error` as before. Covered by R4; no row edits `run/nodes.py`.
- Existing tests that pin the old behaviour and change, each named in the code report: `tests/test_command_run_overlay.py` (the helper `_refused` asserts `ctx.runs == []`), `tests/test_command_python_path.py` (lines 65 and 74 compare `ctx.runs`) and `tests/test_check_at_base.py` (line 286 compares the number of runs). No test pins a signature: `CommandRun` is built by keyword only, `to_json` gains `reason` only for a run that holds one, so `tests/test_reliability.py` keeps comparing equal.
- Tests that carry no id of the edited specs and name an edited file only in a comment, left out of the verification: `tests/test_loop_report_closed_sets.py` and `tests/test_loop_report_conditions.py` (comments about `run/nodes.py`, which no row edits); `tests/test_workflow_packages.py` (runs each package's own tests, none of which reads a refused run or `reason`; the engine suite in CI runs it).
- The assumption of the caps (500 paths, 33,554,432 bytes, 255 bytes) has no source in the repository: the hand-off declares it and CRO-B6 and CRO-B7 state the numbers, so the plan takes them as the spec gives them.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A call at the base whose engine `PYTHONPATH` names a place inside the workspace or the main checkout, a link into either included, starts nothing, makes no checkout, is refused before any stored result and returns `not_started` with the reason `not a base run: environment reaches the workspace or main checkout`; no file of the workspace changes, and a call in the workspace or with an outside or relative entry is not refused | CRO-B8, CRO-AC8 |
| R2 | AC 1 | A route the engine does not read (an installed pointer, another variable) is run as an ordinary run at the base with no refusal and no mark, and the overlay spec states that limit | CRO-B9, CRO-AC9 |
| R3 | AC 2 | Every refused call (command text, overlay, python path, environment at the base) is an entry of the check's `commands` with the state `not_started`, in the order asked, and is counted in `command_count` | CRR-B8, CRR-AC6 |
| R4 | AC 2 | A command whose process cannot be created returns `not_started: true`, `finished: false` and no exit code, and its entry reads `not_started` | CRR-B9, CRR-AC7 |
| R5 | AC 2 | An entry whose state is `not_started` or `killed` holds `reason` from the closed set of CRR-B10 and no other word, with no argument text and no file content | CRR-B10, CRR-AC8 |
| R6 | AC 2 | The run says whether the command failed: `ran_and_failed` is yes only for a run that finished with an exit code other than 0, for a reused run too; `exit_code` of a refused call and of a command that did not start stays none; existing call sites keep working | CRR-B11, CRR-AC9 |
| R7 | AC 3 | An overlay path whose first component is `.git`, one with a NUL byte and one with a component over 255 bytes are refusals (`not_started`, reason, no checkout, no exception) | CRO-B6, CRO-AC6 |
| R8 | AC 3 | An overlay of more than 500 distinct paths or more than 33,554,432 bytes in all is a refusal; a path named twice counts once | CRO-B7, CRO-AC7 |
| R9 | AC 4 | A call with no overlay and a clean environment, the key, the clean-up, and the refusals of CRO-B2 and CRO-B3 are as before | CRO-B1, CRO-B2, CRO-B3, CRO-B4, CRO-B5, CRR-B5, CRR-B6, CRR-B7, CRO-AC1, CRO-AC2, CRO-AC3, CRO-AC4, CRO-AC5, CRR-AC4, CRR-AC5 |

## 2. Phases

### Phase 1: Overlay paths and bounds are refusals

Goal: a `.git` first component, a NUL byte, a component over 255 bytes, more than 500 distinct paths and more than 32 MiB are each returned as `not_started` with a reason before any checkout, and every other overlay refusal and the key stay as they were (R7, R8, R9).
Weight: light

### Phase 2: A run at the base is refused when its environment reaches the workspace

Goal: a call at the base whose engine `PYTHONPATH` leads into the workspace or the main checkout is refused before any stored result, process or checkout, with the workspace byte for byte unchanged, and the routes the engine does not read still start; proven by a fixture workflow driven through `run` (R1, R2, R9).
Weight: medium

### Phase 3: A command that did not run to its end is visible and is not a failure

Goal: every refused call, missing program, killed command and unstarted command is an entry of the check's `commands` with a `reason` of the closed set, and `ran_and_failed` on the run answers yes only for a command that finished with a failing exit code; the three existing tests that pinned an unlisted refusal are changed (R3, R4, R5, R6, R9).
Weight: medium

### Phase 4: The change note

Goal: the unreleased 0.12.0 change notes hold one entry for the refusals, the record entries and the reading of a failed run, with the ids of the criteria it proves, and the repository's version and change-note tests pass (R1, R3, R5, R7).
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_run_overlay.py tests/test_base_run_environment.py tests/test_command_run_reuse.py tests/test_check_record_commands.py tests/test_check_at_base.py tests/test_command_python_path.py tests/test_commands_left_to_the_gate.py tests/test_command_killed.py tests/test_command_turn_checks.py tests/test_killed_command_facts.py tests/test_self_check.py tests/test_stop_document.py tests/test_detail.py tests/test_reliability.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_cause_bindings_documents.py tests/test_specs_name_no_workflow.py tests/test_engine_names_no_workflow_setting.py tests/test_released_change_notes.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step writes the rows of every phase and the proof table (one row for each of AC 1 to AC 4, with the test file and the command above that runs it). The test files the rows will name: `tests/test_command_run_overlay.py` (CRO-AC6, CRO-AC7 and the changed `_refused` helper), `tests/test_base_run_environment.py` (new; CRO-AC8, CRO-AC9), `tests/test_check_record_commands.py` (CRR-AC6, CRR-AC7, CRR-AC8 and the `MAYBE` route of R6), `tests/test_command_run_reuse.py` (CRR-AC9), `tests/test_command_python_path.py` and `tests/test_check_at_base.py` (the pinned assertions). The code rows name `plugins/tempergraph/engine/src/tempergraph/run/commands.py` (the `reason` and `ran_and_failed` of `CommandRun`, its `to_json`, the environment test, the missing program flag) and `plugins/tempergraph/engine/src/tempergraph/run/checks.py` (the order of refusals, the overlay bounds, adding refused runs, the reasons, `command_run_from`, `command_entries`, `run_alone`); the change-note row names `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json`.

## 4. Docs to update

- None. The two specs and the two decision records the run edits were written by discovery; no other document is made false, since the stop and detail documents count and copy `commands` by state and the states do not change. The change note is the one file of kind `chore`.
