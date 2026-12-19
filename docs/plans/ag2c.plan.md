---
task: ag2c
complexity: simple
status: completed
specs: [plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md, plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md, plugins/tempergraph/docs/specs/gate-and-human.spec.md, plugins/tempergraph/docs/specs/budgets-and-failures.spec.md]
---

# Plan: close the soft denial's pause under the adjusted criterion 3

## 0. Hand-off

- Triage note: `docs/tasks/ag2c.triage.md`
- Hand-off: `docs/tasks/ag2c.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/executor-antigravity-outcome.spec.md` (EAG-B6, AGO-B1 to AGO-B19, EAG-AC9, AGO-AC1, AGO-AC5, AGO-AC15), `plugins/tempergraph/docs/specs/run-settings-and-overrides.spec.md` (RST-B29, RST-AC8). HUM-B24 and BUD-B11 are cited by the hand-off's reading list; the rule they give is the one RST-B29 states for the class `unclassified`, and the code that applies it (`plugins/tempergraph/engine/src/tempergraph/run/tool_access.py`, lines 50-75 and 78-101) was read instead of opening the two specs again.
- Extra files opened, beyond the hand-off's reading list: `plugins/tempergraph/engine/tests/test_antigravity_gate.py`, `test_antigravity_classify.py` and `test_antigravity_shapes.py` (the files the rows change), `plugins/tempergraph/engine/src/tempergraph/run/tool_access.py` and `run/gate.py` lines 290-320 and 368-369 (what an entry and the payload hold), `executors/capabilities.py` lines 65-81 (the `antigravity` tool map has no `Bash`, so the denied name `Bash` has no capability), `tempergraph.commands.json` and `tempergraph.regenerations.json`, and `docs/plans/ag2b.plan.md` (the verification list of the run this one continues).
- Why this design: run ag2b built everything but the closing of criterion 3. Read as the caller adjusted it, the criterion is already met by the engine: the pause has cause `tool_access`, spends nothing and offers the entry `{capability: None, class: unclassified, fix: "retry with --feedback naming the permitted way, or stop"}` that RST-B29 states for a class with no grant. No source file changes and no spec changes (AGO-AC5 proves the cause and the spent counters; RST-AC8's one scenario covers the grantable shell case only), so the plan adds a test that proves RST-B29's last clause for the soft denial's pause, and two tests that pin what the other criteria built, because the files that prove them already pass at the base commit and so need a guard row to stay in the proof table.
- Left to the plan, settled: RST-AC8's no-grant clause is proved by row 1.1 (R2). The row AC 3 of `docs/tasks/ag2b.report.md` stays as the record of that run; the report of this run gives AC 3 as done under reading (a) of the hand-off and does not take reading (b), which would change EAG-B26. The hand-off's `Reach` item is that report; it changes no file.
- Triage uncertainties: none. Assumptions A1 to A4 hold as written; A1 is checked by rows 1.2, 1.3 and the verification commands.
- Tests not run and why: none left out. Tests that name an edited file by its path are `test_antigravity_classify.py` (names `test_antigravity_gate.py`) and the edited files themselves; both are in the first command. `tests/test_refused_call_class.py`, `tests/test_source_rules.py` and `tests/test_antigravity_containment.py` are in it as the neighbours of the pause entry and of criterion 12. No spec is edited, so no spec-form or spec-budget test is tied to this plan.
- Hand-off for a person: no file under `.claude/` changes.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 3 | A session result built from the soft-denial outcome (the observed one and the one whose tool step ended DONE) pauses the attempt with cause `tool_access`, spends no retry and no infra try, and is not rerun after a backoff | EAG-B6, EAG-AC9, AGO-AC5, BUD-B1, BUD-B11 |
| R2 | AC 3 | The pause for the denied name of a soft denial, a name that has no capability of the executor, lists it with class `unclassified`, offers `retry` with feedback or `stop`, and offers no grant and no allowed command | RST-B29, RST-AC8, HUM-B24 |
| R3 | AC 1, AC 2, AC 4, AC 5, AC 6, AC 7, AC 8, AC 9, AC 10, AC 12 | Every observed fixture still gets the class word its row of the table gives, with the marks of its behaviour, and the outcome still starts no process and registers nothing | AGO-B1, AGO-B3, AGO-B6, AGO-B7, AGO-B11, AGO-B12, AGO-B14, EAG-B14, AGO-AC1, AGO-AC4, AGO-AC6, AGO-AC7, AGO-AC8, AGO-AC9, AGO-AC10, AGO-AC12 |
| R4 | AC 11, AC 13 | The table of `agy` shapes still holds the rows and statuses that criterion 11 names, and the new fixtures still hold only the neutral forms `-<flag>` and `<text>` | AGO-B19, AGO-AC15, EAG-AC3 |

## 2. Phases

### Phase 1: The soft denial's pause and the guards of the built criteria

Goal: the pause of a soft denial is proved to offer the feedback fix and no grant, and the proof files of the other criteria carry a test that pins what ag2b built.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | RST-AC8 | Add `test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3`, run for both variants of `soft_denial_variants()` (the observed stream and the one whose tool step ended DONE) through `run_gate` on the `antigravity` stand-in. It asserts that the pause has `reason` `tool_access` and `decisions` holding `retry` and `stop`; that the one entry named `Bash` has `capability` null, class `unclassified`, and a `fix` that names `--feedback` and `stop`; that no entry of the pause has class `undeclared_tool` and no `fix` of any entry holds `--grant` or `--allow-command`; and that one step session ran and `sleeps` is empty. The comment carries `RST-AC8, RST-B29, AGO-AC5; AC 3`. `test_a_soft_denial_pauses_for_tool_access_and_spends_nothing_AGO_AC5` stays as it is. No type or signature changes, and no other test pins what the row adds | ✓ 2026-12-19 | The pause of a denied name that has no capability of the executor offers the feedback fix and no grant, as run ag2b built it; the row pins it and so may pass at the base commit |
| 1.2 | test | R3 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | AGO-AC1 | Add `test_each_observed_fixture_has_the_class_word_of_its_table_row_AGO_AC1_AC1`: for each row of `exit_table()` (imported from `.test_antigravity_shapes`) whose status starts with `observed`, each fixture the row names gives, through `outcome_of`, the row's class word, and `ok` is true exactly when that class is `success` or `tool_failed` (AGO-B6, AGO-B7), with `infra_cause` null for `invalid_invocation`, `not_stream_output`, `unrecognised` and every error-result class. The comment carries `AGO-AC1, AGO-B3; AC 1, AC 2, AC 4, AC 5, AC 6, AC 7, AC 8`. The new test has an id, so `test_every_new_test_carries_a_criterion_id_AGO_AC1_AC14` keeps passing. No type or signature changes | ✓ 2026-12-19 | Every observed fixture keeps the class word and the `ok` mark that its row of the table gives (AGO-B1, AGO-B3); the criteria 1, 2, 4 to 8, 9, 10 and 12 were built by run ag2b and this pins them |
| 1.3 | test | R4 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | AGO-AC15 | Add `test_the_rows_of_criterion_11_are_present_with_their_status_AGO_AC15_AC11`: through `exit_table()` an observed row exists for exit 0 with class `success`, exit 0 with class `soft_denial` (naming the fixture `observed/s05-soft-denial.jsonl`), exit 1 with `unknown_conversation` and with `unknown_model`, exit 2 with `invalid_invocation` and exit 0 with `not_stream_output`; an `assumed, not observed` row exists for the exit codes 124, 137 and 130 and for the classes `sign_in_expired` and `allowance_spent`; and the fixtures of the last two observed rows hold only the neutral forms `-<flag>` and `<text>` (AC 13). The comment carries `AGO-AC15, EAG-AC3; AC 11, AC 13`. No type or signature changes | ✓ 2026-12-19 | The table keeps one row per scenario that criterion 11 names with its observed or assumed status, and the privacy of the new fixtures; both were built by run ag2b and this pins them |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 3 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 4 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 5 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 6 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 7 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 8 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 9 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 10 | `plugins/tempergraph/engine/tests/test_antigravity_gate.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 11 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 12 | `plugins/tempergraph/engine/tests/test_antigravity_classify.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |
| AC 13 | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py tests/test_refused_call_class.py tests/test_source_rules.py` |

## 4. Docs to update

- None. No source file and no spec changes: the pause entry that criterion 3 reads under the caller's adjustment is stated by RST-B29 and HUM-B24 as it stands, and the ag2b task notes stay as the record of that run.
