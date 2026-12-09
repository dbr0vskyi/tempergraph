---
task: l1c
complexity: complex
status: planned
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

### Phase 2: Closed lists hold every word the engine writes

Goal: each enum, model name and tool name field of the table draws on a closed list that is built from the engine's own words, and a test fails when a word is added to the engine and not to the list.
Weight: medium

### Phase 3: Ids are checked against declared and assigned names

Goal: the report build and the gate share one set of names, a writer no longer names its own value, and an alias or a record-only name is in no report.
Weight: medium

### Phase 4: The gate reads the built values and the ledger lists two reasons

Goal: a credential shape is refused in any field and in the built text, a field the list lacks is withheld whatever its value, and the two withheld reasons have their own ledger keys.
Weight: medium

### Phase 5: The change note and the whole run

Goal: the change note stands in `0.12.0.json` with its date, and the full test suite, lint and types pass.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_fields.py tests/test_loop_report_closed_sets.py tests/test_loop_report_gate.py tests/test_loop_report_ids.py tests/test_loop_report_real_shape.py tests/test_loop_report_types.py tests/test_filing.py tests/test_filing_rule_from_runs.py tests/test_friction_replay.py tests/test_gate_back.py tests/test_loop_issues.py tests/test_loop_issue_context.py tests/test_loop_summary.py tests/test_loop_child.py tests/test_loop_failure_facts.py tests/test_loop_issue_text.py tests/test_report_withheld.py tests/test_answer_issue_section.py tests/test_environment_causes.py tests/test_pause_findings_at_final_exit.py tests/test_repeat_classes_live_issues.py tests/test_spec_budget.py tests/test_spec_form.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

The expand step adds the rows of each phase and the proof table, one row for each of AC 1 to AC 5, with each test file the rows create added to the first command.

## 4. Docs to update

- None
