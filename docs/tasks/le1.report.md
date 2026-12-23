# Code report: le1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac1_one_call_stores_one_record_and_starts_no_session` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac2_the_writer_is_person_only_for_a_person_and_no_option_sets_it` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_defect_records_note.py::test_ppd_ac4_a_canary_in_a_note_is_in_the_local_listing_and_nowhere_else` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_defect_records_write.py::test_ppd_ac5_a_bad_line_refuses_the_whole_file_naming_its_number` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_defect_records_finding.py::test_ppd_ac8_a_record_gives_its_thread_one_finding_that_a_withdrawal_removes` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_defect_records_loop.py::test_ppd_ac11_an_agents_record_files_only_when_the_parameter_is_one` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_defect_records_read.py::test_ppd_ac7_the_per_run_figure_counts_records_of_runs_inside_the_window` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_defect_records_finding.py::test_ppd_ac10_the_fix_verb_follows_the_finding_and_filed_counts_since` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_shell_skills.py::test_operator_records_a_defect_found_after_a_pass` |

## Verification

The phases built the rows in five visits; this visit was the join. All 36 rows of the plan carry their marks and the plan's status is `completed`.

- `cd plugins/tempergraph/engine && python -m pytest`: not run by hand; run once through the preview (`tempergraph self-check`), see the gate's result. Phase runs: phase 1 `test_defect_records_write.py` (15 passed); phase 2 `test_defect_records_finding.py` and `test_defect_records_write.py` passed; phase 3 `test_defect_records_note.py` and `test_defect_records_loop.py` (7 passed); phase 4 `test_defect_records_read.py`, `test_autonomy.py` and `test_defect_records_write.py` (45 passed); phase 5 `test_shell_skills.py` passed (re-run in this visit, 40 tests, `-n 0`).
- `cd plugins/tempergraph/engine && ruff check src tests`: clean at the end of phases 3 and 4.
- `cd plugins/tempergraph/engine && mypy`: the first preview of this visit failed with 2 errors in `improve/defect_figures.py` (phase 4's `table` sorted rows typed `dict[str, object]`); fixed by typing `rows` as `list[dict[str, Any]]`; mypy then showed no issues in 272 source files, and `tests/test_defect_records_read.py` passed (6 tests, `-n 0`).
- `cd plugins/temperspec-tgraph && python -m pytest`, `cd plugins/doc-refresh-tgraph && python -m pytest`, `cd plugins/release-notes-tgraph && python -m pytest`: not run by hand; run through the preview or left to the gate.

## Deviations

- Phase 2, row 2.2: the `improve analyse` check runs as its own test on a fixture package, because the `demo` fixture has no package folder.
- Phase 2, row 2.3: the test moves the first record's finding and the fix back in time so that only the second thread's record counts as a sighting since the fix.
- Phase 2, row 2.6: the finding's `workflow_version` is `None`, because the record holds no version.
- Phase 2: the order of test then source was shown for SRC-B6 by removing the source changes of rows 2.4, 2.5 and 2.7 and seeing `test_ppd_ac8` fail, then restoring them. The other specs were not searched for behaviours this change might make false (procedure step 7).
- Phase 3, row 3.2: the listing clause (canary in the text and `--json` listing of a thread's records; a record given no note lists none) moved to phase 4 and is built with row 4.5 and its test; the listing test was removed from `test_defect_records_note.py`.
- Phase 3, row 3.7: `hand_to_loop` takes one thread, and an import can span several, so `cmd_defect` calls it once per thread (inline, one drain per thread).
- Phase 4: `cmd_defects` refuses a selector whose `run.jsonl` is absent with exit 2 naming the thread, because `_one` accepts a nonexistent workflow/task. In the not-enough-runs case the figure holds `runs` 0 (not null) with `value` null and `not_derived` `not enough runs`. The no-host test patches `child.GhCodeHost` to raise, since the reading verb and the report have no host injection point.
- Phase 5: the skill's step 4 adds a pointer to `improve defect --help` for the closed words; the changelog entry `E0.13.0-4` uses the surface `cli` (the first attempt wrote `verb`, which the change-note schema refuses; `test_the_running_engine_versions_change_note_exists_and_its_rise_is_right` failed at the gate on it and passes now).
- Specs read for step 7: only those the plan names (`post-pass-defect-records.spec.md`, `plugin-shell.spec.md`, `filed-finding-recurrence.spec.md`, `improvement-data.spec.md`, `caller-provenance.spec.md`); no other spec was searched, so a behaviour of a spec outside that list that this change makes false would not have been found here.
- Join visit: one annotation in `improve/defect_figures.py` (row 4.3's file) to make mypy pass; no other file changed beside the plan's status and this report.
- Gate fix (`test_every_built_option_is_documented`, CLI-AC7): `--severity`, `--decidable`, `--fix-commit` and `--note` of `improve defect` appeared in no spec. The plan named no row for it, so I added one scenario to PPD-B1 in `plugins/tempergraph/docs/specs/post-pass-defect-records.spec.md` that gives the call with those options. No behaviour or criterion id was added or changed. `tests/test_contract_tables.py` and `tests/test_spec_form.py` pass (`-n 0`).
- No row is left unmarked.
