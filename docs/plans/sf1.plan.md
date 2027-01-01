---
task: sf1
complexity: complex
status: in-progress
specs: [plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md]
---

# Plan: the setup fallback check reads the reason under Not covered in any letter case

## 0. Hand-off

- Triage note: `docs/tasks/sf1.triage.md`
- Hand-off: `docs/tasks/sf1.handoff.md`
- Specs read: `plugins/temperspec-tgraph/docs/specs/setup-scope-statement.spec.md` (SSS-B1 to SSS-B4, SSS-AC1 to SSS-AC4)
- Code read: `plugins/temperspec-tgraph/workflow/temperspec/checks.py` (lines 877-976), `plugins/temperspec-tgraph/workflow/temperspec/routing.py` (lines 160-257), `plugins/temperspec-tgraph/workflow/temperspec/specfmt.py` (lines 148-171), `plugins/temperspec-tgraph/tests/test_setup_scope.py` (whole file), `plugins/temperspec-tgraph/changes/0.11.0.json` (first entry and last entry)
- Extra files opened beyond the hand-off's reading list: `tempergraph.commands.json` (the commands the verification may start with); and searches of `plugins/temperspec-tgraph/tests` and `plugins/tempergraph/engine/tests` for tests that glob the spec folder, read `overview.spec.md` or name `checks.py`. `prompts/setup.md` was not opened: `routing.scope_line` (line 228) already writes the sentence SSS-B1 asks for into the brief, so SSS-B1 holds at the base and no row changes the brief.
- Why this design: the check keeps its rule (a contiguous substring of the reason after white space is collapsed) and changes only what it reads and how it compares: the lines of the `Not covered` section, folded to one letter case. The fix keeps the section name and the words, so a step that follows it writes a sentence the check accepts. `ts-set-fallback` is the only check of the package whose fix text a step can follow word for word and still fail (the inventory in the hand-off), so no other check changes.
- Complexity: `complex`, because phase 1 is marked `Weight: heavy (large-context)`. The phases (2) and the commands (2) are under the limits, and the rows do not exist yet, so their count is not measured here. Phase 1 needs a large reading set: its rows name `checks.py` (4,911 lines, alone far over 200,000 bytes) and `test_setup_scope.py`, and the rows' files together are over the byte limit. The expand step writes the rows.

How the hand-off's lines are settled:

- U3 (the `Not covered` section and a missing one): R1 and R2. The section is read with `fmt.sections` and a lower-cased heading, as `_setup_evidence` reads `Evidence`; lines under a `###` heading inside it stay in the section, as the reader keeps them; a note without the section yields no lines, so `ts-set-fallback` fails (as SSS-B3 says) beside the `ts-set-form` finding that already exists. No row pins the `###` case: it follows from the reader and no spec criterion states it.
- The match (fold of case, collapse of white space): R1. Case is folded with `casefold` on both sides and white space is collapsed with `" ".join(text.split())`; only white space may stand between the words, so a bullet or quote marker between two wrapped lines hides them, as SSS-B2 states.
- Criterion 5 and the test of the note with no reason: R2 and R5. That test holds a second assertion that differs at the base: the words written as a capitalised sentence, as the fix says, pass (SSS-AC4).
- The fix text: R2. It is reworded so that it leads a step to a sentence that starts with the words, keeps the section name `Not covered` and the words `the request names no component folder`, and keeps the message and the severity `warning` (`outcome.json`, unchanged).
- A repository with one component folder: R3. The scope still carries the words when the request names none and no reading session starts; SSS-B1 to SSS-B3 cover it and no row adds a case, because no criterion of the task asks for one.
- Tests go in `plugins/temperspec-tgraph/tests/test_setup_scope.py`, each carrying its SSS criterion id in its name or in a comment; the existing `test_ts_set_fallback_…` stays as it is.
- The release note: R1. One entry in `plugins/temperspec-tgraph/changes/0.11.0.json`, its id read again at the base (the last one seen is `E0.11.0-18`), its line within 25 words, its proof SSS-AC2 to SSS-AC4. The stamp is the operator's at landing, and no row edits it.
- The inventory of criterion 4 goes into the code report, with the place and the reason of each check left as it is (the hand-off's list, each place read again by the code step).

Tests left out of the verification list, with why: `plugins/temperspec-tgraph/tests/test_file_spec_index.py` holds `glob("*.spec.md")` only inside text it writes into a temporary repository, not a read of this package's spec folder; every other test that reads the package's spec folder or `overview.spec.md` is in the first command.

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | `ts-set-fallback` passes a setup note whose `Not covered` section holds the words `the request names no component folder` in any letter case, with any white space, a line break included, between them and other words around them; the package's unreleased change notes carry one line for a user about it | SSS-B2, SSS-AC2 |
| R2 | AC 2 | `ts-set-fallback` fails a note whose `Not covered` section lacks the words, also when another section holds them, and the fix of its finding names `Not covered` and the words, so that a step which writes a capitalised sentence beginning with them passes | SSS-B3, SSS-B4, SSS-AC3, SSS-AC4 |
| R3 | AC 3, AC 6 | The owning spec states where the words are written (the brief of the setup step tells it so, SSS-B1) and how the check reads them, each behaviour with an acceptance criterion a test decides; a test through the setup step's brief carries SSS-AC1 and no test only searches a document's text; the spec stays within 400 lines and 30,720 bytes | SSS-B1, SSS-AC1 |
| R4 | AC 4 | `ts-set-fallback` is the one check of the package whose fix text a step can follow and still fail, and its fix is the one fixed; the code report lists every other check that compares a fixed phrase of a step's note with a case-sensitive or whole-document substring, with its place and the reason it stays | SSS-B4, SSS-AC4 |
| R5 | AC 5 | The model-free tests are: the words capitalised at the start of a `Not covered` bullet (passes), the words only in another section (fails), the words nowhere (fails, with the second assertion that the fix's words written as a capitalised sentence pass), each failing at the base commit, and no further test because no other check is fixed | SSS-AC2, SSS-AC3, SSS-AC4 |

## 2. Phases

### Phase 1: The fallback check reads Not covered

Goal: `ts-set-fallback` passes when the `Not covered` section holds the words in any letter case and any wrapping, fails when they stand only outside it or nowhere, and gives a fix whose words a step can follow to a passing note, with the tests that prove it and the one that pins the brief.
Weight: heavy (large-context)

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 1.1 | test | R3 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | SSS-AC1 | Add `test_sss_ac1_the_setup_brief_tells_where_to_state_that_the_request_names_no_folder`: through a run of the setup step (as `_run` does) on a repository with no overview spec and folders `api/`, `web/`, the brief holds the sentence about `Not covered` and `routing.NAMES_NONE` when the request names neither; it does not when the request names `api/`, nor when an overview spec exists | ✓ 2027-01-01 | The brief sentence `routing.scope_line` already writes, which the change must not alter |
| 1.2 | test | R1, R5 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | SSS-AC2 | Add `test_sss_ac2_the_reason_under_not_covered_passes_in_any_letter_case`: with a request naming no folder, `ts-set-fallback` passes for a `Not covered` bullet opening with the words capitalised and followed by a comma and other words, for the words in capitals broken by a line break and an indent after `names`, and for the words in lower case with other words before and after | ✓ 2027-01-01 | |
| 1.3 | test | R2, R5 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | SSS-AC3 | Add `test_sss_ac3_the_reason_outside_not_covered_fails`: `ts-set-fallback` fails for a note whose `Not covered` holds `None` and whose `Anomalies` section holds the words, and for a note that holds them in no section | ✓ 2027-01-01 | |
| 1.4 | test | R2, R4, R5 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | SSS-AC4 | Add `test_sss_ac4_the_fix_names_not_covered_and_the_words_and_following_it_passes`: the finding's fix of a note with the words nowhere names `Not covered` and `routing.NAMES_NONE`, and the same note passes once `Not covered` holds a capitalised sentence starting with those words | ✓ 2027-01-01 | |
| 1.5 | code | R1, R2, R4 | `plugins/temperspec-tgraph/workflow/temperspec/checks.py` | | In `_setup_scope` (line 946 onwards) read the lines of the `Not covered` section (`fmt.sections` with a lower-cased heading, as `_setup_evidence` reads `Evidence`; no lines when the section is missing), collapse white space with `" ".join(text.split())`, and compare with `casefold` on both sides; fail otherwise with the same message and severity and a fix that says to write under `Not covered` a sentence that starts with the words `the request names no component folder`; no other check changes | ✓ 2027-01-01 | |

### Phase 2: The release note

Goal: the unreleased version's change notes carry one entry, written for a user, saying the setup step's fallback check accepts the reason however the sentence is capitalised.
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed | Guard |
|---|---|---|---|---|---|---|---|
| 2.1 | chore | R1 | `plugins/temperspec-tgraph/changes/0.11.0.json` | | Append entry `E0.11.0-19` (id read again at the base), audience operator, kind behaviour, surface document, migrate action none with a reason, proof SSS-AC2, SSS-AC3, SSS-AC4, and a line within 25 words saying the setup step's fallback check accepts the reason however the sentence is capitalised | ✓ 2027-01-01 | |

## 3. Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py`
- `ruff check plugins/temperspec-tgraph/workflow/temperspec/checks.py plugins/temperspec-tgraph/tests/test_setup_scope.py`
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py tests/test_spec_budget.py tests/test_release_content.py tests/test_docs.py -n 0`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |
| AC 2 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |
| AC 3 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |
| AC 4 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |
| AC 5 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |
| AC 6 | `plugins/temperspec-tgraph/tests/test_setup_scope.py` | `cd plugins/temperspec-tgraph && python -m pytest tests/test_setup_scope.py tests/test_gate_criteria.py tests/test_package_neutrality.py tests/test_spec_budget_and_moved_ids.py tests/test_temperspec.py tests/test_code_mode.py tests/test_discovery_preview.py tests/test_discovery_reread.py tests/test_entry_point_prompt.py tests/test_plan_reading.py tests/test_reading_limit.py tests/test_triage_needs.py tests/test_outcome_gate.py tests/test_outcome_pause.py tests/test_side_by_side_runs.py tests/test_file_spec_index.py tests/test_decision_accepted.py tests/test_discovery_sizes.py tests/test_independent_review.py tests/test_parallel_reading.py tests/test_change_notes_content.py tests/test_change_note_p7.py` |

## 4. Docs to update

- None. The owning spec and the overview entry are already written by discovery; the release note is a new entry of a phase-2 row, not a document the change makes false.
