---
task: e2a
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/gate-readers.spec.md, plugins/tempergraph/docs/specs/observability-and-cost.spec.md, plugins/tempergraph/docs/specs/independence-guard.spec.md, plugins/tempergraph/docs/specs/map-unit.spec.md, plugins/tempergraph/docs/specs/judge-and-verdict.spec.md, plugins/tempergraph/docs/specs/budgets-and-failures.spec.md, plugins/tempergraph/docs/specs/durability-and-resume.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/contracts.spec.md, plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md]
---

# Plan: a gate runs read-only reader sessions between its check and its judge

## 0. Hand-off

- Triage note: `docs/tasks/e2a.triage.md`; hand-off: `docs/tasks/e2a.handoff.md`.
- Specs read: `plugins/tempergraph/docs/specs/gate-readers.spec.md` (RDR-B1 to RDR-B19, RDR-AC1 to RDR-AC12), `plugins/tempergraph/docs/specs/observability-and-cost.spec.md` (OBS-B22, OBS-AC9), and the specs the hand-off lists: independence-guard, map-unit, judge-and-verdict, budgets-and-failures, durability-and-resume, gate-and-human, contracts, check-contract-and-command-runs. The decision record `new-node-kinds-keep-the-gated-unit` holds: readers add no node and no verdict.
- Extra files opened, beyond the hand-off's reading list, and why: `run/gate.py` (440-520: where a list fault stops a run, the pattern the `readers` stop follows), `run/council_run.py` (120-205: a session result kept under its key so that a resume takes the ended session), `run/runner.py` (500-545: a `Drain` books the sessions it carries, once), `executors/standins.py` (how scripted replies, calls and timeouts reach a fixture), `tests/test_map.py`, `tests/test_guard_facts.py`, `tests/test_judge_launch_sites.py` (the fixture styles the new tests copy), `settings.py` 287, `author/blueprint.py` 48 and `author/compare.py` 92 (the gate-key lists of assumption A4), `observe/detail.py`, `observe/report.py`, `improve/digest.py`, `improve/report_sets.py` (session-kind buckets and the closed sets of record kinds and stop reasons), `data/changelog/0.12.0.json` and `package/changelog.py` (the form of a change note), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands; `data/changelog` is bookkeeping and the stamps are regeneration outputs, so no row writes a stamp).
- Why this design: the readers run inside the gate node's judge call (`_judge_session`), after the check passed and before the judge prompt is rendered, so no node and no verdict is added; a reader is a judge-kind launch (`run_judge`, the judge's view set, alias and folders), which gives every executor a kind it can run and gives the guard's discard rule for free. The list is read by the map's reader of lists, generalised into one function both call, so the map's behaviour is unchanged. A reader's ended result is kept under its session folder as the council keeps one, so a resume starts only the readers that have not ended.
- Lines of the hand-off's `Left to the plan`, each settled:
  - U8 (scheduling): the readers run one after another in the order of the list, because RDR-B5 and RDR-B14 bind only the order and the cap check before each reader, and `_hold` reserves for no gate of a plain unit; the cap check before each reader is R7. "A kind any executor can run": a reader is launched as the judge is, with the base read, search and list views every executor has (GRD-B7): R4.
  - U9 (calibration seeds, criteria set): the readers change neither; `render_judge`'s new input defaults to nothing, so `improve/calibration.py` and `improve/proposals.py` render as before: R2. The tests that pin them are named in section 3 (`tests/test_calibration.py`, `tests/test_proposal_judge.py`, `tests/test_judge_block_place.py`).
  - A4 (tests pinning the gate's keys): none found by search of `check_timeout_s`, `judge_may_skip`, `retry_budget` and `fields(Gate`; `VERIFICATION` in `settings.py` and the blueprint's `GATE_KEYS` are lists of a setting's and a blueprint's own keys, and `readers` is neither a setting nor a blueprint field, so no row edits them. The code step reports any test it has to change, with the reason.
  - A gate of a map, contest, council, ask or sub-workflow unit, and a gate whose judge has no tools (GRD-B14): the spec states no refusal for them (RDR-B2 refuses only a gate with no judge), so validation adds none. Readers run wherever the gate's judge session starts for an attempt; a tool-less judge gives its readers no tool. No row.
  - The stop of RDR-B4 in the stop document and the detail document, the pause that leaves out `proceed` (HUM-B27), a record of the list as the map's `map_items`, the judge's `unread` mark and its opened-files count, an operator layer for a reader's limits, a setting for readers: the specs state none of them, so no row builds one.
  - The raised judge level (JRK): a reader takes the alias the gate declares for its judge (`model` or `inherit`) before any risk level raises it: R4.
  - A thread begun before readers were declared: no reader state exists and RDR-B19 holds: R2.
  - The list read once for the attempt (RDR-B3): the list is kept beside the attempt's kept results, and a resumed attempt takes it from there: R8.
  - The session kind `reader` in the buckets (`SessionKind`, `digest.KINDS`, `detail.JUDGE_KINDS`, `report.JUDGE_KINDS`) and the new record kind and stop reason in the closed sets: phase 4.
  - A test that pins the 4,000-character cut and carries JDG-B11: phase 2.
  - The change note and the report naming `readers` and `Reader results`: phase 5.
- Complexity: `complex`. Signs: 5 phases (limit 3), one heavy phase, and more than 12 task rows and 10 files (nodes, judging, mapping, contracts, api, validate, gate, detail, report, digest, report_sets, a new module, the change note and the tests).
- Tests not run, with why: `plugins/temperspec-tgraph/tests/test_continued_thread.py` names `tempergraph/run/judging.py` only in a comment and tests the package's own fixtures.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A gate declares `readers` (items from a published value, an instruction, `max_items`, `timeout_s`, `session_options`); the list is read as a map's is, validation refuses each bad declaration with its own code, and a list that cannot be used, repeats an id or is too long stops the run with exit 4 and reason `readers` before any session | RDR-B1, RDR-B2, RDR-B3, RDR-B4, RDR-AC1, RDR-AC2 |
| R2 | AC 1 | A gate that declares no readers, or whose list is empty, is as on the base: its judge prompt, digests, run-log records, state and ledger rows hold nothing of readers; the existing tests pass unchanged and the report names the declaration `readers` and the heading `Reader results` | RDR-B1, RDR-B10, RDR-B19, RDR-AC11 |
| R3 | AC 1, AC 4 | The readers run after the gate's check passed and before its judge session, each of them ended with a result or a reason before the judge starts; a failed check, an upstream claim and a step's self-check start none | RDR-B5, RDR-B6, RDR-AC3 |
| R4 | AC 2 | A reader runs on the executor, alias, view set and readable folders of its gate's judge with no write tool and the declared time limit and options, is given an engine brief, the instruction and its item and nothing of the step's account, and a call outside its views discards that reader's result alone | RDR-B7, RDR-B8, RDR-B9, RDR-AC4, RDR-AC5 |
| R5 | AC 2 | Each result stands in the judge's prompt under `Reader results`, after the check's evidence, marked as data, in list order under its item's id and cut to 4,000 characters, and each item not read is named with `timed_out`, `failed`, `empty` or `outside_call`, also when no result stands | RDR-B10, RDR-B11, RDR-B12, RDR-AC5, RDR-AC6, RDR-AC12 |
| R6 | AC 2, AC 4 | The gate's verdict comes from its judge alone: a reader that failed or timed out neither passes nor fails the gate and spends no retry, infra try or loop count | RDR-B13, RDR-AC7 |
| R7 | AC 3 | Each reader is a recorded session of kind `reader` with its own cost, tokens, time and outcome, counted in the unit's, the run's and the cost cap's totals; the cap is checked before each reader, a usage limit pauses the gate, and the run log names each reader's item and standing | RDR-B14, RDR-B15, RDR-B18, RDR-AC8, RDR-AC10, OBS-B22, OBS-AC9 |
| R8 | AC 3 | A drained, stopped or crashed attempt resumes with only the readers that have not ended, under the same attempt number, and the judge gets the results of all of them; a later attempt reads every item and shows its judge only its own results | RDR-B16, RDR-B17, RDR-AC9 |
| R9 | AC 4 | With a scripted check and judge through `start` and `resume`, a fixture gate of three items of which one times out hands its judge two results and the name of the third, a failed check starts no reader, and the unit keeps its self-check and its criteria set | RDR-B5, RDR-B6, RDR-B12, RDR-B17, RDR-AC3, RDR-AC5 |

## 2. Phases

### Phase 1: The declaration, its validation and the list

Goal: a gate declares `readers`, validation refuses each bad declaration with its own finding code, and the map's reader of lists serves a gate's list with the map's behaviour unchanged.
Weight: medium

### Phase 2: The results block in the judge's prompt

Goal: the judge's prompt carries, only when results or items not read are given, the `Reader results` block after the check's evidence, and the check's evidence and a result are cut to 4,000 characters with one rule.
Weight: light

### Phase 3: Readers between the check and the judge

Goal: a gate that declares readers reads its list, runs one reader session for each item after its check passed, discards the result of a reader that called outside its views, names each item not read, and starts its judge only after every reader has ended, with the verdict the judge's alone.
Weight: heavy (large-context)

### Phase 4: Cost, record and resume

Goal: each reader is a session of kind `reader` counted in the unit's, the run's and the cost cap's totals, the run log names each item and its standing, and a drained or resumed attempt starts only the readers that have not ended.
Weight: medium

### Phase 5: The change note and the whole proof

Goal: one change note in `0.12.1.json` names the declaration and the heading, and the existing tests that pin what readers touch pass unchanged.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_map_concurrent.py tests/test_judging.py tests/test_guard_facts.py tests/test_judge_launch_sites.py tests/test_map.py tests/test_validate.py tests/test_judge_block_place.py tests/test_usage_limit.py tests/test_calibration.py tests/test_proposal_judge.py tests/test_judge_reread.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_closed_sets.py tests/test_compiler.py tests/test_contest_docs.py tests/test_release_content.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_specs_name_no_workflow.py tests/test_stop_now_cost.py tests/test_run_log.py tests/test_reports.py tests/test_reservations.py tests/test_route_arm_share.py tests/test_run.py tests/test_promotion.py tests/test_events.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The three new test files are written by the run: `tests/test_gate_readers.py` (phases 1 and 3), `tests/test_gate_readers_prompt.py` (phase 2) and `tests/test_gate_readers_resume.py` (phase 4). The expand step writes the rows and the proof table, with one row for each of AC 1 to AC 4.

## 4. Docs to update

- None. The specs `gate-readers.spec.md`, `observability-and-cost.spec.md` and the specs `README.md` index were written by discovery, and every behaviour the code builds is stated there; `data/changelog/0.12.1.json` is a change note the phase 5 row writes, not a document made false.
