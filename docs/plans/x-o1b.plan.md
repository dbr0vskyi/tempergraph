---
task: x-o1b
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/stop-document.spec.md, plugins/tempergraph/docs/specs/stop-document-bound.spec.md, plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md, plugins/tempergraph/docs/specs/stop-document-attempt-history.spec.md, plugins/tempergraph/docs/specs/run-detail-document.spec.md, plugins/tempergraph/docs/specs/local-observability-store.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/subworkflow-unit.spec.md, plugins/tempergraph/docs/specs/contracts.spec.md]
---

# Plan: the stop document carries the run facts the operator script printed, and is never wrong

## 0. Hand-off

- Triage note: `docs/tasks/x-o1b.triage.md`; hand-off: `docs/tasks/x-o1b.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/stop-document.spec.md`, `stop-document-bound.spec.md`, `stop-document-run-facts.spec.md`, `stop-document-attempt-history.spec.md` (same folder). Discovery already wrote them; this plan changes no spec. Code read from the hand-off's list: `observe/stop_document.py`, `observe/detail.py` (lines 300-364, 400-432, 480-570, 685-697), `cli/main.py` (926-979, 1108-1118, 1484-1495), `durability/status.py` (160-286), `run/log.py` (50-104), `run/nodes.py` (1940-1970, 2452-2506), `run/runner.py` (1286-1296, 1591-1593), `store/logs.py` (118-142); tests `test_stop_document.py`, `test_why_verb.py`, `test_stop_at_pause.py`, `test_subworkflow_pause.py`, `test_read_only_contract.py`.
- Extra files opened, and why: `tempergraph.commands.json` (the commands a verification line may start with) and `tempergraph.regenerations.json` (what the code step must not hand-edit: the stamps of the workflow packages, regenerated after the code step); `tests/fixtures/workflows.py` (grep: the engine's fixture workflow is `two_step`, which has no parallel block, so the parallel case of AC 4 needs a fixture the code step builds in the new test file); `engine-cli.spec.md` and the guides folder (grep for `why`, to find documents the change makes false: none does, see section 4).
- Why this design: every new fact is read from what `build` already holds (status row, checkpoint snapshot, run log folded with the detail document's `_Fold`), so no record and no verb contract changes (A1 of the triage note). The model gains the keys STD-B1 names, `fit` gains the four new lists, and `cmd_why` gains the read-error branch. Four phases, each ending on a state where the engine suite passes.
- Settled lines of the hand-off's `Left to the plan` (each is covered by the requirement named):
  - U8, the command of a gate with no step (R7): the check's folder is `checks/<unit>/1` (`nodes.py` lines 1956, 1964-1965), so the command is `tempergraph logs <thread> --kind check --session <unit>.1`, and the builder learns that the check ran a command from the folder test the newest-attempt path already uses (`stop_document.py` lines 212-213). The real-run test (STD-AC15) runs the command and compares its output with the folder.
  - A map item's attempt has its folder under `checks/<unit>.<item>/<attempt>` while `logs --session` reads `checks/<unit>/<attempt>` (`store/logs.py` lines 133-134): no criterion asks, so no requirement covers it and the builder keeps its present output for it; it is a candidate issue named in the code report.
  - Shared folder of STD-B27 (R8): a child's output sits under the parent thread's `checks/<unit>`; the command is withheld, `output` null and `output: not recorded`, when a check record of another scope (the parent's own records, or another child's) names the same unit as the one the stop names.
  - STD-B7 for a stopped thread (R9): the unit is `run.stopped.unit` of the snapshot, then the last of `run.path.units` as `resume` falls back (`runner.py` lines 1290-1291, 1591-1593), then none; the item stays none.
  - STD-B26 (R10): `build` catches the read error where the status row and the snapshot are read and returns a model of `thread_id`, `workflow`, `state` `unreadable` and `error` (the class name only); `cmd_why` prints one line and exits 0; a state `none` still exits 2 and an error after both reads succeeded stays exit 1. U4 is closed as the spec states it (exit 0); the open question of the hand-off keeps its default.
  - A gate with no attempt (R4): `attempt.gate` null, `attempt.repeat_cause` null, `attempt.earlier` empty; the text says `no gate verdict recorded`.
  - A contest's entries (R4): `attempt.earlier` holds the entries of the newest one's own slot that come before it in the fold's order, skipping a skipped one; a unit with no earlier entry has an empty list.
  - `last_pause` (R5): the newest `pause` record of the unit before a `human` record of that unit, paired by `unit` and `child`; a child's pause names its unit as `<child>/<unit>` as STD-B7 does; a map's pause names no item at the answer, so the item of the paired pause is shown.
  - Session count (R1): `cost.sessions` is `cost.counters.sessions` of the status row, null when the row lacks it.
  - Loop counters (R1): `budgets` names each counter once as `<unit>.retries` and `<unit>.loops.<target>`; the checkpoint's counter and the `budget` record's `<unit>.loops:<target>` are one entry, the record giving the cause; `command_killed` and other recorded counters are listed under `<unit>.<counter>`.
  - Text layout (R11): the lines hold the words `not recorded`, `none recorded`, `no gate verdict recorded`, `output: not recorded` and `last answered pause: none recorded`.
  - Size (R12): `LISTS`, `_holder` and `_item` of `stop_document.py` gain `budgets`, `earlier`, `units` and `events`, in that order after the six old ones; the worst case of every stop kind is the test of STD-AC12.
  - `why.sh` is not in this repository (a search found none), so no row removes a file; the operator removes it at merge.
  - Idle states (a thread with no counter charged, no log, no answered pause) are scenarios of SDR-B1, SDR-B6, SDR-B8 and are covered by R1, R3, R5; `why` is repeatable and stores nothing, so an upgrade has nothing to migrate (R13).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The document gives the budgets used with limit and cause, the four costliest units largest first with the left-out count, and the session count; a fact the log or row lacks is not recorded | SDR-B1, SDR-B2, SDR-B3, SDR-AC1, SDR-AC2 |
| R2 | AC 1 | The document gives the engine version, the newest segment and the sequence number of the newest record | SDR-B4, SDR-B5, SDR-AC3 |
| R3 | AC 1 | The document gives the last six records of the detail document's kinds, newest first, scrubbed and clipped, and the exact `events --since` command that prints the oldest of them first | SDR-B6, SDR-B7, SDR-AC4, STD-B20 |
| R4 | AC 2 | The document gives the gate verdict of the newest attempt with its route target, the repeat cause, and two earlier attempts of the visit, one line each, with the older ones counted | SDH-B1, SDH-B2, SDH-B3, SDH-AC1, SDH-AC2 |
| R5 | AC 2 | For a thread that is not paused the document gives the unit, item, kind and reason of the last answered pause, or says none was recorded | SDR-B8, SDR-AC5 |
| R6 | AC 3 | A criterion graded `N/A` is not listed in `unmet` and is counted in `attempt.judge.not_applicable` | STD-B15, STD-AC7 |
| R7 | AC 3 | A gate with no step whose check ran a command gives the command that prints that check's full output | STD-B23, STD-AC15 |
| R8 | AC 3 | A pause inside a sub-workflow's child gives the command that prints the child's check output, or `not recorded` when another unit of the same name shares the folder, and never another check's output | STD-B14, STD-B27, STD-AC19 |
| R9 | AC 4 | A stopped thread names the unit the stop recorded, also when a parallel unit wrote a later record | STD-B7, STD-AC4 |
| R10 | AC 4 | A thread whose checkpoint cannot be read prints one `unreadable` line naming the error, exits 0, prints no traceback, and in JSON holds `schema_version`, `thread_id`, `workflow`, `state` and `error` only | STD-B26, STD-AC18 |
| R11 | AC 5 | `schema_version` stays 1 and STD-B1 names every key; the text and JSON forms hold the same facts, a missing fact shows as `not recorded` or null | STD-B1, STD-B18, STD-B19, STD-AC1, STD-AC9 |
| R12 | AC 5 | The text form stays at most 4,000 characters for every stop kind with the new lists, each list left out from its end in the order of STD-B21, and the counts are in both forms | STD-B21, STD-B22, STD-AC11, STD-AC12, STD-AC13 |
| R13 | AC 5 | `why` writes nothing and starts no process, no record of the run changes, each new test carries its criterion's id, at least one test for each of AC 1 to 4 reads state a real run wrote, and the engine suite, `ruff check src tests` and `mypy` pass | STD-B3, STD-AC2, SDR-AC1, SDR-AC2, SDR-AC3, SDR-AC4, SDR-AC5, SDH-AC1, SDH-AC2 |

## 2. Phases

### Phase 1: A document that is right or says it cannot be built

Goal: a stopped thread names the unit its checkpoint recorded, and `why` on an unreadable checkpoint prints one `unreadable` line and exits 0 with no traceback (AC 4); each case has a test, the unit case on a thread a real run stopped while a parallel unit wrote a later record.
Weight: light

### Phase 2: Lists with no noise and no dead end

Goal: `N/A` criteria leave `unmet` and are counted in `not_applicable`; a gate with no step gives its full-output command; a child's pause gives the child's output command or `not recorded` (AC 3), proved on real runs for the gate with no step and for the pause inside a child.
Weight: medium

### Phase 3: The run facts and the attempt history

Goal: the model holds `budgets`, `units`, `cost.sessions`, `run`, `events`, `events_command`, `last_pause`, `attempt.gate`, `attempt.repeat_cause` and `attempt.earlier`, in both forms, with each fact not recorded shown as such (AC 1, AC 2), proved on threads a real run stopped, among them one stopped on its fourth attempt and one stopped after a resume and after a pause answered with `retry`.
Weight: heavy (many-tests)

### Phase 4: The bound, the two forms and the read-only contract

Goal: `fit` counts and leaves out the four new lists in the order STD-B21 gives, the text form of every stop kind stays within 4,000 characters in the worst case of STD-AC12, the two forms hold the same facts, and the read-only and no-process checks run over threads whose documents hold the new facts (AC 5).
Weight: medium

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- None. The four stop specs already state every behaviour (discovery wrote them) and no other document names a key of the stop document: `engine-cli.spec.md` names the verb only, and the guides name `why` only for the machine's turn wait, which does not change. `why.sh` is not in this repository. The engine's changelog and release data are bookkeeping files the release step writes.
