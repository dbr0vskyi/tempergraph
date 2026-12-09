---
task: l1c
complexity: complex
status: in-progress
specs: [plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md, plugins/tempergraph/docs/specs/loop-report-fields.spec.md, plugins/tempergraph/docs/specs/loop-report-gate.spec.md, plugins/tempergraph/docs/specs/loop-filing-state.spec.md, plugins/tempergraph/docs/specs/version-metadata.spec.md]
---

# Plan: record whole, restrict once at the report build

## 0. Hand-off

- Triage note: `docs/tasks/l1c.triage.md`; hand-off: `docs/tasks/l1c.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/loop-report-fields.spec.md` (LRF-B3, B4, B5, B8, B13, B21, B22, B23, AC1, AC4, AC9 to AC11), `plugins/tempergraph/docs/specs/loop-report-gate.spec.md` (LRG-B1 to B3, AC1 to AC3), `plugins/tempergraph/docs/specs/loop-filing-state.spec.md` (LFS-B19 and its dependency rows), `plugins/tempergraph/docs/specs/friction-filing-decisions.spec.md` (FFD-B17, B20, AC17, AC21 as the hand-off names them), `plugins/tempergraph/docs/specs/version-metadata.spec.md` (VER-B9, B28, B32 as named). Discovery has already written every spec change; the plan edits no spec.
- Code read: `improve/record.py` (250-288), `improve/report_sets.py`, `improve/report_gate.py`, `improve/report_fields.py`, `improve/filing.py` (278-286, 334-372, 646-694, 1440-1495), `improve/issue_context.py` (25-135, 390-415), `improve/reports.py` (215-314) and the tests `test_loop_report_closed_sets.py`, `test_loop_report_gate.py`, `test_loop_report_ids.py`, `package/changelog.py` (30-80), `data/changelog/0.11.0.json`, `site/blog/releases.json`, each as the reading list names it.
- Extra files opened beyond the reading list: `tempergraph.commands.json` and `tempergraph.regenerations.json` (the declared commands, and the files a regeneration writes: the stamps of the three workflow packages, which get no row), `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (line 58, the only guide that lists the withheld reasons; it stays true, so it is not listed under Docs to update), `.claude/rules/site.md` (the change note needs a date in `site/blog/releases.json`).
- Why this design: the record keeps what trunk keeps, so the cut and the three tests that assert it go and the tests the branch edited return to trunk's text; every restriction sits in the gate over the built report, which holds one set of names (what the workflow declares plus what the engine assigns) and one closed list for each enum, model name and tool name field, and which no longer lets a writer name its own value. The words of `ENTERED_FROM` and `DECISIONS` are built from the places where the engine writes them, so that a test reads the engine's own sets.
- Left to the plan, settled one by one:
  - U6 (which proof of AC 1 counts): both. Each of the 15 test files named by the task is compared with `dbr0vskyi/trunk` at `d84d2654` (A2) and restored to trunk's text; an edit stays only when it adds a test or a line and changes or removes no line of trunk, and the code report lists each such file with its reason (R1). A new test proves the record on a fixture run (R2).
  - U7 (the order at the 25 USD ceiling): phases run in the order 1 to 5; phase 1 is the blocking defect and comes first, the change note (phase 5) comes last and is the first to give way; at the ceiling the code report says which rows stand.
  - U8 (the one place): the gate over the built report, with the names it holds. `_emit` stops giving a value its own name; `_ds_names`, `names_of`, `record_names` and `finding_names` are each checked against LRF-B3 and LRF-B21: the declared names, the thread id, the machine id, the thread reran and a session name with no item stay; a thread alias, an item, a failed id, a blocker and a name only a record holds go (R4).
  - The gate reads the built report: besides the fields the writers emit, `check` reads the built title, labels, body and comment text for a credential shape (the digest form exempt, LRG-B3) and names the section the text stands in; the record holds the field and the section and no part of the value (LRG-B2) (R5).
  - `friction-filing-decisions.spec.md` is at its size limit: no row edits it.
  - Words of a decision: `deadline` joins those of `Decision.word`, and the sets of `entered_from` are built from the four files that write them (R6).
  - EVT-B12 in `run-events.spec.md` lists fewer `entered_from` words than the engine writes. It is not made false by this change, so it is not edited; the code report names it as a lead for an issue.
  - Change note: this branch's schema has `note`; the row writes `0.12.0.json` in that schema and adds its date to `site/blog/releases.json`; if `tests/test_version_places.py` or `tests/test_package.py` refuse a note beside engine 0.11.0, the code report says so (R8).
  - An old thread whose ticket holds no declared names reads `not recorded` for each declared id and its `check_fail` finding files; R2's test proves it; no further row.
  - The two withheld reasons meet in one filing only through `record_filing`, so R7's test feeds results to it as `tests/test_report_withheld.py` does.
  - `loop_summary` has no member for `refused_value` and LFF-B4 and LFF-B7 word "its ids"; the task asks for neither, so no row.
- No row names a file under `.claude/`; no change is left for a person there.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The loop records a finding with every id of the id form, whether or not the workflow declares it: the cut and its helper are removed from the recording path, the tests that assert the cut are rewritten to assert the whole record, and each existing test file the branch edited is restored to trunk's text or listed with its reason | FFD-B20, FFD-AC21 |
| R2 | AC 1, AC 3 | A `check_fail` finding whose failed ids no declaration names is recorded with them and filed, its report reads `not recorded` for the requirement, and the id is in no title, label, body or comment; proven on a fixture run | FFD-B17, FFD-AC17, LRF-B13, LRF-B3, LRF-AC10 |
| R3 | AC 2 | Each field of type `enum`, `model name` or `tool name` of the table writes only a word of its closed list, and a canary word in its position is in no report while the report is still filed | LRF-B4, LRF-B5, LRF-B22, LRF-AC9 |
| R4 | AC 3 | An id is published only when the workflow declares it or the engine assigns it, at the build and at the gate; a thread alias, an item, a failed id, a blocker and a name only a record holds are in no field | LRF-B3, LRF-B21, LRG-B2, LRF-AC10, LRG-AC2 |
| R5 | AC 4 | A credential-shaped value is refused whatever its field and the gate reads the built values and text, not the list of declared names; a credential-shaped value in an undeclared field is withheld as `undeclared_field`; the declared type of each field describes what is written, the `os` value included | LRF-B8, LRG-B1, LRG-B2, LRF-B1, LRF-AC1, LRF-AC4, LRG-AC1, LRG-AC2 |
| R6 | AC 5 | Every word the engine writes for `entered_from` (`join` included) and for a decision (`event` and `deadline` included) is in its closed list, built from the engine's own definitions, and a test fails when the engine adds a word the list lacks | LRF-B23, LRF-AC11 |
| R7 | AC 4 | A report withheld for `refused_value` and one withheld for `undeclared_field` for the same cause and repository are two withheld reports in the ledger | LFS-B19, LFS-AC19 |
| R8 | - | The release's change note `0.12.0.json` holds one entry for this change, with its date in the site's release list | VER-B9, VER-B28, VER-B32 |

## 2. Phases

### Phase 1: The record is whole

Goal: the loop records the findings and cause records it recorded on trunk, and the existing tests pass in trunk's text.
Weight: heavy (many-tests)

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1, R2 | `plugins/tempergraph/engine/tests/test_loop_record_whole.py` | FFD-AC21, FFD-AC17, LRF-AC10 | New file. A fixture run (stand-in executor, no workflow named) whose `check_fail` names a failed id that no declaration names: `record_exit` writes the findings file and cause record with that id kept, equal to what `causes.derive` returns for the same segment (nothing cut); the loop child files it; the report reads `not recorded` for the requirement; the id is in no title, label, body or comment. Also a finding whose `failed` holds a declared id and an undeclared id keeps both in the record |  |
| 1.2 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_report_ids.py` | FFD-AC21 | Replace `test_a_finding_about_a_sub_workflow_unit_keeps_the_criteria_the_child_declares` and `test_a_failed_id_that_no_declaration_names_is_cut_from_a_finding_of_the_exit` (they call `record.cut_to_declared`) with tests that run `record_exit` and assert the finding keeps every failed id, the child's declared criterion and the undeclared one alike; remove the `record` import use of the cut. No other test of the file pins a changed signature |  |
| 1.3 | test | R1 | `plugins/tempergraph/engine/tests/test_filing_rule_from_runs.py` | AC 1 | Restore the file to the text of `dbr0vskyi/trunk` at `d84d2654` (`git show d84d2654:<path>`): line 106 expects `["c-x", "c-y"]` again and the check at line 126 fails a declared and an undeclared id again. A remaining edit is listed in the code report with its reason, and only when it adds a test or a line and changes no line of trunk |  |
| 1.4 | test | R1 | `plugins/tempergraph/engine/tests/test_answer_issue_section.py` | AC 1 | Restore to trunk's text at `d84d2654`; keep only an added test or line that changes none of trunk's, and list it in the code report with its reason |  |
| 1.5 | test | R1 | `plugins/tempergraph/engine/tests/test_environment_causes.py` | AC 1 | Restore to trunk's text at `d84d2654` (the `no_failing_thing` expectations at lines 103 to 106 return to trunk's); list a kept addition with its reason |  |
| 1.6 | test | R1 | `plugins/tempergraph/engine/tests/test_filing.py` | AC 1 | Restore to trunk's text at `d84d2654` (the failing-thing rule at lines 304 to 343 returns to trunk's); list a kept addition with its reason |  |
| 1.7 | test | R1 | `plugins/tempergraph/engine/tests/test_friction_replay.py` | AC 1 | Restore to trunk's text at `d84d2654`: the `declares` argument goes, the replay of lines 214 to 261 compares findings with and without ids as on trunk; list a kept addition with its reason |  |
| 1.8 | test | R1 | `plugins/tempergraph/engine/tests/test_gate_back.py` | AC 1 | Restore to trunk's text at `d84d2654`: the `declares` argument goes; list a kept addition with its reason |  |
| 1.9 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_child.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.10 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_failure_facts.py` | AC 1 | Restore to trunk's text at `d84d2654`: the assertions `item=i2`, `item=i3` and `item=i1` are presences again, the fixture record is `attempt_end` again and the gate reason is `needs_owner` again; list a kept addition with its reason |  |
| 1.11 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_issue_context.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.12 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_issue_text.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.13 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_issues.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.14 | test | R1 | `plugins/tempergraph/engine/tests/test_loop_summary.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.15 | test | R1 | `plugins/tempergraph/engine/tests/test_pause_findings_at_final_exit.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.16 | test | R1 | `plugins/tempergraph/engine/tests/test_repeat_classes_live_issues.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason |  |
| 1.17 | test | R1 | `plugins/tempergraph/engine/tests/test_report_withheld.py` | AC 1 | Restore to trunk's text at `d84d2654`; list a kept addition with its reason. Row 4.2 adds the ledger test afterwards |  |
| 1.18 | code | R1, R2 | `plugins/tempergraph/engine/src/tempergraph/improve/record.py` | | Remove `_declared_ids` and `cut_to_declared` and make `record_exit` use `causemod.derive(seg, ivs, row.get("grants") or (), starter=starter)` as trunk does, so every id of the id form stays in `failed`; drop imports the removal leaves unused. `filing._names_failing_thing` is unchanged: it counts any non-empty `failed`, so the finding files again |  |

### Phase 2: Closed lists hold every word the engine writes

Goal: each enum, model name and tool name field of the table draws on a closed list that is built from the engine's own words, and a test fails when a word is added to the engine and not to the list.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 2.1 | test | R6 | `plugins/tempergraph/engine/tests/test_loop_report_engine_words.py` | LRF-AC11 | New file. Reads the engine's own definitions, not a copy: the words of `Decision.word` (`typing.get_args` of the annotation in `contracts.py`), the `"decision":` literals of `run/runner.py` (`deadline`, `usage_limit` and the `d.word` ledger form), and, by `ast` over `run/nodes.py`, `run/gate.py`, `run/rerun.py` and `run/subrun.py`, every string or f-string prefix given as `entered_from` (`join`, `start`, `proceed`, `rerun`, `back`, `rewind`, `rearm`, `resume`). Asserts each decision word is in `report_sets.DECISIONS` and each entered-from word, up to the first `:`, is in `report_sets.ENTERED_FROM`, so it fails when the engine adds a word the list lacks. Asserts a run-log line with `entered_from=join` and an answered `event` decision read as written, not `not recorded` |  |
| 2.2 | test | R3 | `plugins/tempergraph/engine/tests/test_loop_report_closed_sets.py` | LRF-AC9 | Add a test that walks `report_fields.FIELDS`, takes every field of type `enum`, `model name` or `tool name`, builds a report whose record puts a single-word canary in that field's position (a record key through `issue_context.LOG_TYPES`, the environment, the answers, the evidence, the title and labels), files it, and asserts the canary is in no title, label, body or comment, the field reads `not recorded` and the report is still filed. Add a case that a model name the run's `session_opened` reported and a tool the view catalog maps are written. The existing subset checks at lines 200 to 222 stay |  |
| 2.3 | code | R6 | `plugins/tempergraph/engine/src/tempergraph/improve/report_sets.py` | | Build `DECISIONS` from the words of `contracts.Decision.word` (`get_args`) plus the ledger words the runner writes (`deadline`, `usage_limit`, the existing `none` and the person's words already listed), and add `join` to `ENTERED_FROM` beside `rearm`; the list keeps the `<word>:<unit>` form that `based` reads. No import of `report_fields`, `issue_context` or `filing` is added |  |
| 2.4 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` | | Give every field of type `model name` a closed list: `_allowed` returns, for `model` and `models`, the names an executor reported in a `session_opened` record of the run (and the model names the ticket declares), and for `alias` and `aliases` the declared aliases; `build` and `log_lines` pass the list to `_typed`, so a model name outside it is left out. `unknown_tools` and `tool` keep the tool catalog plus the granted tools |  |
| 2.5 | code | R3 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | In `_env_rows`, the evidence writer and the log writers pass `allowed=` for every `enum`, `model name` and `tool name` emission (environment `models`, `aliases`, `efforts`, `executors`, `judge_executor`; the answers' `model`, `decision`, `operator_reason`; the log's `model` and `tool`) from `report_sets.closed` and the run's reported names, so the gate and the build read the same list; a word outside it reads `not recorded` and the report goes out |  |

### Phase 3: Ids are checked against declared and assigned names

Goal: the report build and the gate share one set of names, a writer no longer names its own value, and an alias or a record-only name is in no report.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 3.1 | test | R4 | `plugins/tempergraph/engine/tests/test_loop_report_ids.py` | LRF-AC10 | Add tests with a canary in each place: a thread alias, an item, a failed id no declaration names, a blocker, and a name only a record holds. Each is recorded (rows 1.x) and is in no field, title, label, body or comment of the built report. A declared name, the thread id, the machine id, the thread reran and a session name with no item are written. A writer that emits an `id` value of its own is refused by the gate: no value stands as its own name |  |
| 3.2 | test | R4 | `plugins/tempergraph/engine/tests/test_loop_report_gate.py` | LRG-AC2 | `Collector.emit` loses its `names` argument and `Collector` takes the one set of names: change `inject` (line 45) and the direct uses at lines 130 and 196 to 203 to build `report_gate.Collector(names=frozenset({...}))`; add a test that an `id` the set does not name is `refused_value` and one the set names passes |  |
| 3.3 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/report_gate.py` | | `Collector.__init__` takes `names: frozenset[str]` (what the workflow declares plus what the engine assigns); `emit` loses `names` and `_problem` checks every `id` against the collector's set; `allowed` stays per emission |  |
| 3.4 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | `_emit` stops giving a value its own name (the `frozenset({value})` branch goes) and drops the `names` parameter; each `report_gate.Collector()` (lines 1460 and 1481) becomes `Collector(names=_ds_names(ds))`; the writers' `_emit(..., names)` calls at lines 415, 544 to 546, 612 to 628, 666, 692, 720, 762, 773, 782 and 851 lose the argument. `_id` and the writers still admit against the same set |  |
| 3.5 | code | R4 | `plugins/tempergraph/engine/src/tempergraph/improve/issue_context.py` | | Check `record_names`, `finding_names` and `names_of` against LRF-B3 and LRF-B21 and cut what does not belong: unit, child, thread, a session key with no item, the finding's workflow, unit, child, parent, thread, rerun and machine stay; a thread alias, an item, a failed id, a blocker and any name only a record holds are never names. `log_lines` shows `alias` only when the ticket declares it |  |

### Phase 4: The gate reads the built values and the ledger lists two reasons

Goal: a credential shape is refused in any field and in the built text, a field the list lacks is withheld whatever its value, and the two withheld reasons have their own ledger keys.
Weight: medium

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 4.1 | test | R5 | `plugins/tempergraph/engine/tests/test_loop_report_gate.py` | LRG-AC1 | Add tests: a writer that emits an undeclared field with a credential-shaped value is withheld as `undeclared_field`, not refused for its value (LRF-AC4); a credential-shaped value in a field of each type (`id`, `enum`, `model name`, `tool name`, `engine text`, `package text`, `version`, `time`, `flag`) is `refused_value`, the digest form exempt; a built title, label, body or comment text holding a credential shape is refused with the section it stands in, the result holding no part of the value; the `os` value is one `enum` word of the machine's list and `os_release` a `version` (LRF-AC1) |  |
| 4.2 | test | R7 | `plugins/tempergraph/engine/tests/test_report_withheld.py` | LFS-AC19 | Add a test that feeds `reports.record_filing` two results for one cause and repository, one `refused_value` and one `undeclared_field`, and asserts two withheld rows with those reasons; and that two of the same reason are one row |  |
| 4.3 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/report_fields.py` | | `admit` refuses a credential-shaped string in every string type (`version`, `time`, `flag` words included; the `digest` form stays exempt, LRG-B3), not only in `_CREDENTIAL_TYPES`; the declared types of the table describe what is written (`os` is an `enum`, `os_release` a `version`) |  |
| 4.4 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/report_gate.py` | | `check` also takes the built text (title, labels, body and comment as strings) and refuses a credential shape in it, the digest form exempt, returning `(refused_value, field, section)` with the section the text stands in and no part of the value; `_problem` returns `undeclared_field` for a field the table lacks whatever its value |  |
| 4.5 | code | R5 | `plugins/tempergraph/engine/src/tempergraph/improve/filing.py` | | At both gate calls (lines 1460 to 1489) pass the built title, labels, body and comment text to `report_gate.check` before any payload is made, and keep the result's `op`, `field` and `section` as now |  |
| 4.6 | code | R7 | `plugins/tempergraph/engine/src/tempergraph/improve/reports.py` | | In `record_filing` (line 285 to 288) key the guard by the op: `once(str(op), d.repo, filing.cause_key(...))`, so a `refused_value` and an `undeclared_field` report of one cause and repository are two withheld rows and two of one reason are one |  |

### Phase 5: The change note and the whole run

Goal: the change note stands in `0.12.0.json` with its date, and the full test suite, lint and types pass.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 5.1 | chore | R8 | `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.12.0.json` | | New file in the schema of this branch (`schema_version` 1, `engine_version` `0.12.0`, one entry shaped like the entries of `0.11.0.json` with `note` and no `line` or `group`): one entry saying the loop records as before and restricts values once, where the report is built. `tests/test_version_places.py` and `tests/test_package.py` are run; if either refuses a note beside engine 0.11.0, the code report says so |  |
| 5.2 | chore | R8 | `site/blog/releases.json` | | Add the key `0.12.0` with `date` (the day of the change), `title` and `intro` in plain words after `0.10.0`, as `.claude/rules/site.md` asks, so `python site/build.py` does not fail on a missing date |  |

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fields.py tests/test_loop_report_closed_sets.py tests/test_loop_report_gate.py tests/test_loop_report_ids.py tests/test_loop_report_real_shape.py tests/test_loop_report_types.py tests/test_filing.py tests/test_filing_rule_from_runs.py tests/test_friction_replay.py tests/test_gate_back.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_loop_failure_facts.py tests/test_loop_issue_text.py tests/test_report_withheld.py tests/test_answer_issue_section.py tests/test_environment_causes.py tests/test_pause_findings_at_final_exit.py tests/test_repeat_classes_live_issues.py tests/test_spec_budget.py tests/test_spec_form.py tests/test_loop_record_whole.py tests/test_loop_report_engine_words.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/tempergraph/engine/tests/test_loop_record_whole.py` | `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fields.py tests/test_loop_report_closed_sets.py tests/test_loop_report_gate.py tests/test_loop_report_ids.py tests/test_loop_report_real_shape.py tests/test_loop_report_types.py tests/test_filing.py tests/test_filing_rule_from_runs.py tests/test_friction_replay.py tests/test_gate_back.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_loop_failure_facts.py tests/test_loop_issue_text.py tests/test_report_withheld.py tests/test_answer_issue_section.py tests/test_environment_causes.py tests/test_pause_findings_at_final_exit.py tests/test_repeat_classes_live_issues.py tests/test_spec_budget.py tests/test_spec_form.py tests/test_loop_record_whole.py tests/test_loop_report_engine_words.py` |
| AC 2 | `plugins/tempergraph/engine/tests/test_loop_report_closed_sets.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 3 | `plugins/tempergraph/engine/tests/test_loop_report_ids.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 4 | `plugins/tempergraph/engine/tests/test_loop_report_gate.py` | `cd plugins/tempergraph/engine && python -m pytest` |
| AC 5 | `plugins/tempergraph/engine/tests/test_loop_report_engine_words.py` | `cd plugins/tempergraph/engine && python -m pytest` |

## 4. Docs to update

- None
