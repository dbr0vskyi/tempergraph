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

The phases built the rows; this visit was the join. It changed no test or spec, and one line of code (see Deviations). Every row of the plan carries its mark and the plan's status is `completed`.

- `cd plugins/tempergraph/engine && python -m pytest`: not run by hand; run through the preview or left to the gate. Phase runs: phase 1 `test_defect_records_write.py` passed; phase 2 `test_defect_records_finding.py`, `test_loop_issues.py` and `test_defect_records_write.py` passed; phase 3 `test_defect_records_loop.py`, `test_defect_records_note.py`, `test_defect_records_write.py` and `test_defect_records_finding.py` passed; phase 4 `test_defect_records_read.py` passed (6 tests); phase 5 `test_shell_skills.py` passed. In this visit `test_defect_records_write.py` passed (21 tests, `-n 0`). No phase ran `test_spec_form.py` after the spec edit of row 5.6.
- `cd plugins/tempergraph/engine && ruff check src tests`: phase 2 was clean on `src` and the finding test; phase 3 fixed one import-spacing finding in the loop test. Not run over the whole of both folders since.
- `cd plugins/tempergraph/engine && mypy`: no phase ran it. The first preview of this visit failed on it with one error at `improve/defects.py:58` (`started` needed a type annotation); the annotation was added, `test_defect_records_write.py` was run again, and the second preview checks `mypy`.
- `cd plugins/temperspec-tgraph && python -m pytest`, `cd plugins/doc-refresh-tgraph && python -m pytest`, `cd plugins/release-notes-tgraph && python -m pytest`: not run by hand; run through the preview or left to the gate.

## Deviations

### This visit

- One type annotation in `improve/defects.py` (`_finished`), to make `mypy` pass. No behaviour changes.

### The reason this visit was sent back for

- Finding 1 (`improve/defects.py`: unit and criterion ids read from the registered catalog, not from the version the thread ran on) was fixed by earlier visits: `_Names.of` reads the package content and the child copies the thread holds. `test_ppd_ac1_the_names_are_those_of_the_version_the_thread_holds` and `test_ppd_ac1_a_childs_units_are_those_of_the_copy_the_thread_holds` pass, so this visit changed nothing for it. A thread that holds no copy is still checked against the registered workflow.

### Left open

- Finding 8 of `le1.review.md` is left, as the plan says: `improve defects <thread>` is refused for a thread whose run folder was removed, while the table and the report still hold its records.
- Finding 10 is left, as the plan says: `child.launch` is called once for each thread of an import.
- From the earlier review, also not addressed: `_write` appends the store, the findings and the notes as separate steps, and `_drop_finding` rewrites the findings file under the defects lock only.

### Phases

- Phase 1: beside row 1.1's two new refusals, the test file got assertions for the fields row 1.5 adds (`run_ended_at`, `workflow_version`, `child`, `child_workflow`, `child_version`), so the new code was test-first. Rows 1.2 to 1.4, 1.6, 1.7 and 1.9 were already in their files and were only confirmed.
- Phase 2: row 2.7 was already in `child.py` and was confirmed. Row 2.2's `improve analyse` check is its own test on a fixture package, because the `demo` fixture has no package folder.
- Phase 3: rows 3.5 to 3.9 were already in place and were checked, not rewritten. `cmd_defect` calls `hand_to_loop` once for each thread of an import, where row 3.9 says once.
- Phase 3, for review: an undeclared criterion shows as `defect:<kind>:redacted`, keeping the kind. LIT-B3 asks for "a fixed word, the same whatever the detail"; it and LRF-B9 are read as holding for each part of the plan's two-part detail, which PPD-B24 and PPD-AC12 state.
- Phase 4: row 4.5 was confirmed in its file. `cmd_defects` refuses a selector with no `run.jsonl` with exit 2, because `_one` accepts a workflow and task that do not exist. With no run in the window the figure holds `runs` 0. The no-host test patches `child.GhCodeHost`, since the reading verb and the report take no injected host.
- Phase 5: the test of row 5.1 was not seen failing, as the skill text of row 5.2 was already in place. The entry `E0.13.0-4` of row 5.5 was already in `0.13.0.json`. PPD-B3's sentence is worded shorter than row 5.6's text to stay within 500 characters, with the same rule. Row 5.1 was marked in an edit of its own.
- The skill's step 4 also points to `improve defect --help` for the closed words, and the change note uses the surface `cli`, which the change-note schema accepts.

### Fixes of earlier visits that no row names

- `improve defect` refuses a workflow name given as a thread.
- PPD-B1 has one scenario that gives the call with its options, because every built option must appear in a spec (CLI-AC7).
- The dry run, autonomy, lift and issue cap of a defect pass come from `runner.loop_filing`, moved out of `runner.hand_to_loop` in `run/runner.py`, using the settings of the thread's last checkpoint.
- `child.process` does not call the loop's proposer for a ticket with the defect lens, and the pass gets the command's executor registry. PRP-B23 speaks of "this run's findings"; a record's pass is read as no run, so that spec is unchanged.
- Possible live session: in an earlier visit, the first failing run of the test of autonomy `propose` reached the proposer on the default executors, before those two fixes. It may have started a real `claude` session; that could not be checked. With the fixes the pass does not reach the proposer.
- No test of this change starts the real model command: the loop tests use the fixture `no_real_model` of `tests/conftest.py` and pass a stand-in executor.

### Specs read for step 7

Beyond the specs the plan names, searched for the lens words, `report --loop`, `lenses`, `agent_record`, `outcome_escape`, the parameter registry, the backlog's cluster and the cause detail. None is made false by the reading above:

- `improvement-data.spec.md` (IMD-B22, IMD-B23, IMD-B27, IMD-B29, IMD-B30): the figure and the parameter stand beside the listed ones.
- `improvement-proposals.spec.md` (PRP-B12, PRP-B23): a cluster of records gains its writer counts.
- `loop-issue-text.spec.md` (LIT-B3), `loop-issues.spec.md` (ISS-B1, ISS-B7, ISS-B10): see the note on the cause detail above; a defect finding carries no note text.
- `friction-causes.spec.md` (FRC-B19), `friction-filing-decisions.spec.md`, `runs-without-a-final-exit.spec.md`: a `defect` finding is left out of the friction judge's list, and only `judge_blocked` causes are those FRC-B19 speaks of.
- `self-improvement.spec.md` (SIL-B1, SIL-B10), `artifact-lens.spec.md` (ALN-B24): the defect pass is no final exit.
- `loop-held-findings.spec.md` (HLF-B1 to HLF-B3, HLF-B7, HLF-B11): a defect finding is held and counted as any fault finding.
- `cause-rates-by-version.spec.md`, `proposal-case-isolation.spec.md` (PCI-B17), `decision-reasons.spec.md`, `run-events.spec.md`: no listed member or list changes.

No row is left unmarked.
