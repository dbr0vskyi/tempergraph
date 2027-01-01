---
task: ua2
complexity: complex
status: planned
specs: [plugins/tempergraph/docs/specs/cause-analysis.spec.md, plugins/tempergraph/docs/specs/cause-analysis-diagnosis.spec.md, plugins/tempergraph/docs/specs/proposer-brief.spec.md]
---

# Plan: a cause analysis is recorded when a sub-cause does not pair, and the sub-cause left out is named

## 0. Hand-off

- Triage note: `docs/tasks/ua2.triage.md`; hand-off: `docs/tasks/ua2.handoff.md`
- Specs read: `plugins/tempergraph/docs/specs/cause-analysis.spec.md` (CAN-B10, CAN-B18, CAN-B29, CAN-B32 to CAN-B34, CAN-AC9, CAN-AC15, CAN-AC16), `plugins/tempergraph/docs/specs/cause-analysis-diagnosis.spec.md` (CAD-B1 to CAD-B5, CAD-B9, CAD-B12, CAD-B13, CAD-AC1 to CAD-AC7), `plugins/tempergraph/docs/specs/proposer-brief.spec.md` (PBR-B12, PBR-AC9). Extra files opened beyond the hand-off's list: `plugins/tempergraph/engine/tests/test_proposer_brief.py` (lines 20-140, to see how a record is planted and what the cause file holds), `plugins/tempergraph/engine/tests/test_cause_analysis.py` (lines 1-300, the helpers `_judge`, `_sub`, `_world`, `_reply`), `tempergraph.commands.json` and `tempergraph.regenerations.json` (the allowed commands; the regenerated outputs are the workflow packages' stamps, which no row edits).
- Why this design: the reading of a reply keeps its place in `diagnose_reply` (`analysis.py`); a sub-cause that has every key and type right and fails only the pairing moves from the `pair` fault to a left-out entry carried on the `Reply`, so the cause's own pair fault is the only source of the reason `pair` and the skip of the second session (CAD-B5) holds unchanged. The entry is written next to `sub_causes[]` in the record body, never inside it, because the issue comment of a recorded analysis and the proposer's cause file read `sub_causes[]` entry by entry. The count is one more number in each row of `improve analyses`. Nothing else is restructured.
- Complexity: `complex`. The front matter names three specs (about 30, 24 and 20 KB), and the rows would name the engine's `analysis.py`, four test files, the guide `plugins/tempergraph/docs/guides/improving-workflows.guide.md` (427 lines, line 182 alone about 6 KB) and the changelog `0.14.0.json` (403 lines); that is over the 200,000 bytes a `simple` plan allows. Phases (3), verification commands (3) and the heavy-phase sign are within their limits. The expand step writes the rows.
- The design the rows follow (settled here, from `analysis.py` lines 89-148, 177-244, 302-344, 548-550 and `analysis_counts.py` lines 24-59):
  - `Reply` gains a last field `sub_causes_left_out: list[dict[str, Any]]` with an empty default. `Reply(` is built once, in `diagnose_reply`; no test constructs it, so no test pins its fields by position.
  - A sub-cause with exactly the five keys, a non-empty cause and place, a share that reads, a list of string ids and a remedy class that is a string, that fails only `_paired`, gives an entry `{index (from 1 in the reply's order), place_class (the place word, else "path"), remedy_class (the reply's when it is in `CLASSES`, else None)}`. A sub-cause of any other fault still adds `sub_causes` to the type faults (`field_type`). The duplicated shape test at `analysis.py` lines 206-210 goes away, and `pair_fault` is set only by the cause's own pair, with the field `remedy_class` (CAD-B3).
  - `judge_reply` writes `sub_causes_left_out` in every body it builds (`[]` for `NoCause`), and `_empty_body` holds `[]`, so the key is in every record the verb writes; the count reads it for `recorded` only. The limit of three counts `len(sub_causes) + len(sub_causes_left_out)` (CAN-B33 scenario 3: the open question of the hand-off, default a, refused `sub_causes`; the triage note's assumption A3 is followed for the shares and every check of the kept sub-causes and not for this limit).
  - `analysis_counts.py`: each row holds `left_out`, the number of `recorded` records whose `sub_causes_left_out` is not empty (a record with no such key counts 0); the text row keeps `<kind>: N analyses, N recorded` as its prefix and adds `, N with a sub-cause left out` after it only when N is above 0. The JSON document of `improve analyses` keeps its `schema_version` 1 (the key is added to a row; a search of `contracts.spec.md` for `analyses` found no document of CON-B14 that names it).
  - `proposer_brief.py` (lines 49-62) reads `sub_causes[]` only, so PBR-B12 needs no source change; its test is a guard (the record with the field is offered as any recorded cause at the base too). `analysis_result.py` (lines 55-83, the issue comment) and `improve show` (`cli/improve.py` lines 962-971, prints the whole stored document) need no change either; `tests/test_loop_analysis_result.py` runs in the verification list.
- The hand-off's `Left to the plan`, one line each:
  - Tests that state the old behaviour (`test_cause_analysis_diagnosis.py` line 88 and `test_cause_analysis.py` lines 239-240): R1 and R2, phase 1 test rows; the line 88 case leaves the reasons table, and the two sub-cause cases of line 239-240 leave the unreadable list and become recorded cases. The `_sub(evidence="run:r1")`, `_sub(cause="")`, bad-share and non-string remedy class cases stay unreadable.
  - The test of CAN-AC16's clause (a sub-cause that does not pair cites no `run:` id and is not refused `uncited`): R1, phase 1.
  - The closed list of CAD-B13 is `CLASSES`: R2, phase 1 (CAD-AC7 test plants a class outside it and one inside it that does not pair).
  - Where the entry is made and which records hold the field: the design above; R2.
  - The limit: R8, phase 1.
  - The text row of `improve analyses`, and `schema_version`: the design above; R3, phase 2.
  - The guide text (lines 182 and 184) and the changelog note: R9, phase 3.
  - The analysis prompt (`analysis.py` lines 363-365) and the pairing rule stay as they are: no requirement covers them, the task puts them out of scope.
  - First use and upgrade: a record written before the field has none; the count reads it as 0 and `improve show` prints it as stored; CAD-B9 scenario 2 and its test in phase 2 cover it. A repeat of the verb writes a record of its own (CAN-B1); no row.
- Tests not run by name and why: none left out. The verification list below holds every test file that carries a CAN, CAD or PBR id, every test that reads the spec files of the specs folder, every test that names `improving-workflows.guide.md` or reads the changelog files, and `tests/test_loop_analysis_result.py` for the comment of a recorded analysis. The packages' regenerated stamps are written after the code step.
- Architectural behaviours: EWB-B2 and EWB-B6 are met (no workflow named; the tests use the scripted executor and a fixture state root).

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | A reply whose cause, place, remedy class, evidence, candidates and confidence read and whose own place and remedy class pair is recorded even when one or more of its sub-causes do not pair; each sub-cause that reads and pairs is kept in `sub_causes[]` in the order given, and a sub-cause left out takes part in no check of the record (citation, place, sentence, `uncited`, shares) | CAN-B32, CAN-B29, CAN-B18, CAN-B10, CAN-B34, CAN-AC9, CAN-AC15, CAN-AC16 |
| R2 | AC 2 | Each sub-cause left out is named in the `recorded` record's `sub_causes_left_out[]` by its `index`, `place_class` and `remedy_class` with no text of the reply, `improve show` prints it, and a pair fault of the cause's own place and remedy class still refuses the analysis `unparsed` with reason `pair` and field `remedy_class`; a sub-cause of any other fault still gives `field_type` on `sub_causes` | CAD-B12, CAD-B13, CAD-B3, CAD-AC6, CAD-AC7, CAN-B18 |
| R3 | AC 3 | `improve analyses <workflow>` counts, for each cause kind, the `recorded` analyses that name a sub-cause left out, as `left_out` in the JSON row and a phrase in the text row, beside the refusals per reason; a record with no `sub_causes_left_out` counts 0 | CAD-B9, CAD-AC5 |
| R4 | AC 4 | The proposer is offered a `recorded` record that names sub-causes left out as any recorded cause: its cause file holds the record's `sub_causes[]` and nothing of those left out | PBR-B12, PBR-AC9 |
| R5 | AC 5 | A second session is skipped for the reason `pair` (which only the cause's own pair now gives) and started for every other unreadable reply, so a reply with an unpaired cause and an unpaired sub-cause is skipped with the field `remedy_class` and one session | CAD-B5, CAD-AC3, CAD-AC6 |
| R6 | AC 6 | Model-free tests, each failing at the base: one unpaired sub-cause with a reading cause (recorded, one entry), every sub-cause unpaired (recorded, `sub_causes[]` empty, one entry for each), the cause's own pair fault (refused `pair`, field `remedy_class`, no entry), and the per-kind count | CAN-AC15, CAD-AC6, CAD-AC7, CAD-AC5 |
| R7 | AC 7 | Every changed behaviour has a criterion a test decides and carries its id; each of the three specs stays within 400 lines and 30,720 bytes; the test that every CAD criterion is carried by a test reaches CAD-AC6 and CAD-AC7 | CAD-AC6, CAD-AC7, CAN-AC15, PBR-AC9 |
| R8 | AC 1, AC 2 | A reply that gives more than three sub-causes is refused `sub_causes` even when some are left out, so `sub_causes_left_out[]` holds at most three entries | CAN-B33, CAN-AC15 |
| R9 | AC 2, AC 3, AC 4 | The guide's description of the record, the count and the proposer's offer, and the engine's changelog of the unreleased version (one note, a line within 25 words for a user) say what the engine now does | CAD-B9, CAD-B12, CAD-B13, PBR-B12 |

## 2. Phases

### Phase 1: Read and record a reply with sub-causes left out

Goal: a reply with a sub-cause that does not pair is recorded with the others kept and each one left out named, and the cause's own pair fault still refuses it `pair` with field `remedy_class`.
Weight: medium

### Phase 2: Count the records that name a sub-cause left out

Goal: `improve analyses` gives each cause kind a `left_out` count and a phrase in the text row, counting only `recorded` records that hold an entry.
Weight: light

### Phase 3: The proposer's offer, the guide and the changelog

Goal: a recorded cause with sub-causes left out is offered to the proposer as any recorded cause, and the guide and the changelog say what the engine does now.
Weight: light

## 3. Verification

- `cd plugins/tempergraph/engine && python -m pytest -n 0 tests/test_cause_analysis.py tests/test_cause_analysis_cli.py tests/test_cause_analysis_diagnosis.py tests/test_cause_rates_cli.py tests/test_claude_executor.py tests/test_gate_judgement_files.py tests/test_proposals.py tests/test_proposer_brief.py tests/test_loop_analysis_result.py tests/test_spec_budget.py tests/test_spec_form.py tests/test_prompt_audit_name_sets.py tests/test_loop_own_proposals.py tests/test_improvement_aims.py tests/test_engine_names_no_workflow_setting.py tests/test_contract_tables.py tests/test_check_back_target_documents.py tests/test_cause_bindings_documents.py tests/test_antigravity_optin.py tests/test_pause_findings_at_final_exit.py tests/test_loop_issue_cap_guide.py tests/test_loop_issues.py tests/test_loop_limits_guide.py tests/test_hold_filing_guide.py tests/test_improving_guide_reports.py tests/test_answer_docs.py tests/test_telemetry_extra.py tests/test_upgrade.py tests/test_repository_tags.py tests/test_repository_versions.py tests/test_package.py tests/test_check_evidence_record.py tests/test_release_content.py`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

## 4. Docs to update

- `plugins/tempergraph/docs/guides/improving-workflows.guide.md`: line 182 says a record holds `sub_causes[]` and that `improve analyses` counts `recorded` and the reasons only, and line 184 says what the proposer is offered; a sub-cause that does not pair is now left out and named in `sub_causes_left_out[]`, `improve analyses` has the `left_out` number, and the proposer reads such a record as any recorded cause
