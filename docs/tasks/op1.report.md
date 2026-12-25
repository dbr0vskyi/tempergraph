# Code report: op1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_read_verb_loading.py::test_a_thread_read_loads_only_its_own_package` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_status_many_threads.py::test_attention_leaves_finished_threads_closed` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_status_lines.py::test_stl_ac1_several_selectors_print_one_line_each_in_order_once` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_status_lines_selectors.py::test_stl_ac6_finished_threads_are_left_out_and_counted` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_last_gate_decisions.py::test_lgd_ac2_five_of_seven_decisions_a_left_out_line_and_the_full_command_last` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_partial_log_reads.py::test_plr_ac1_events_prints_exactly_the_records_the_options_select` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_command_turn_reading.py::test_trr_ac1_the_holder_and_the_three_waiting_runs_are_printed_in_order` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_read_verbs_unchanged.py::test_a_read_verb_writes_nothing` |
| AC 9 | done | Skill text is a document, so its test reads the two `SKILL.md` files: `plugins/tempergraph/engine/tests/test_read_calls_in_skills.py::test_engine_files_are_never_read_by_hand`; no public entry point runs a skill's wording. |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_outside_wait_records.py::test_ord_ac2_the_status_row_names_a_call_that_has_not_ended` |
| AC 11 | done | The limits are those of spec files, so the test reads them: `plugins/tempergraph/engine/tests/test_read_surface_specs.py::test_a_spec_stays_within_its_limits`; no public entry point runs a spec's size. |

AC 3 is also carried, for its second paragraph, by `plugins/tempergraph/engine/tests/test_improve_reads_once.py::test_imd_ac14_a_pass_opens_each_file_once_and_computes_clusters_once`. AC 10 is a cross-cutting criterion; the cases it names are in `test_read_verb_loading.py`, `test_status_many_threads.py`, `test_status_lines*.py`, `test_last_gate_decisions.py`, `test_command_turn_reading.py` and `test_outside_wait_records.py`.

## Verification

The code step ran in seven phases and this visit joined them. Each phase ran only the test files its rows name, as plain commands with `-n 0`:

- Phase 1: `tests/test_read_verb_loading.py`: 18 passed.
- Phase 2: `tests/test_short_record.py`, `tests/test_status_many_threads.py`: passed.
- Phase 3: `tests/test_command_turn_reading.py`: 13 passed; `tests/test_outside_wait_records.py` and `tests/test_loop_report_closed_sets.py` passed in an earlier visit.
- Phase 4: `test_read_verb_loading.py`, `test_status_lines.py`, `test_status_lines_waits.py`, `test_status_lines_selectors.py`, `test_status_many_threads.py`, `test_command_turn_reading.py`: passed.
- Phase 5: `tests/test_last_gate_decisions.py`, `tests/test_partial_log_reads.py`: passed.
- Phase 6: `tests/test_improve_reads_once.py`: passed (it failed first for repeated opens).
- Phase 7: `test_read_calls_in_skills.py`, `test_read_surface_specs.py`, `test_read_verbs_unchanged.py`, `test_run_skills.py`, `test_shell_skills.py`: passed.
- This visit: `cd plugins/tempergraph/engine && ruff check src tests`: all checks passed; `cd plugins/tempergraph/engine && mypy`: no issues in 295 source files.
- The plan's full commands (the engine suite, the temperspec suite, `python .github/check-versions.py`, the site suite) were run once through the preview, as the code step requires; the result is the gate's evidence.

Step 7, the search of specs outside the plan's front matter: I searched the spec folder for `outside_wait`, `short record`, `status --turn`, `--decisions`, `RECORD_KINDS`, `turn_wait`, `attention`, `thread_ids`, `--kind` and the record-kind lists, and read the behaviours found in `run-events.spec.md` (EVT-B8, the envelope: sets no closed list of kinds), `lost-runner-hand-over.spec.md` (LRH-B1, LRH-B5, LRH-AC5: a lost runner is not a finished thread, so it is read in full and its items are unchanged), `loop-held-findings.spec.md` (HLF-B16: loop lines of `attention` are unchanged), `detached-runs.spec.md` (DTR-AC7: an `attention` item for a pause is unchanged), `orchestration.spec.md` (the orchestration item of `attention` is unchanged), and `command-turns.spec.md`, `command-turn-queue.spec.md`, `command-turn-short.spec.md`, `command-turn-holds.spec.md` (`turn_wait` records are untouched; `outside_wait` is a separate kind owned by `outside-result-reading.spec.md`). None is made false by the change.

## Deviations

- Phase 1: rows 1.1, 1.5 and 1.6 were already in their files from earlier commits, so those visits changed no source file and only marked them. Row 1.2 sits in phase 4, as the plan says.
- Phase 3: on the visit that only added the missing mark of row 3.4, no file changed.
- Phase 5: `whole_number(value, option)`, a new helper in `cli/main.py` shared by `why`, `events` and `logs`, stays inside the rows' files. `logs --kind run` with `--record`, `--unit` or `--last` prints each record as a `json.dumps` line, which can differ in spacing from the raw file line. `--last` with `--follow` on a kind other than `run` prints the last lines and does not follow. `why --decisions` finds its thread through `_thread_of`, loading no package and no checkpoint, and its `schema_version` is the literal 1.
- Phase 6: `proposals.clusters` delegates the computing to a new private `_clusters`; `filing._write_analyses` makes one `Reads` for each state root of the pass; `analysis.analyse` makes its own `Reads` when none is given.
- Phase 7: row 7.1's test checks option validity only for `status`, `why`, `events` and `logs`, because nested verbs such as `improve defect` would fail a parser-option check.
- This visit added `AC <n>` to the id comment of the four tests the Rows table names for AC 1, AC 2, AC 5 and AC 6 (`test_read_verb_loading.py`, `test_status_many_threads.py`, `test_last_gate_decisions.py`, `test_partial_log_reads.py`), because they carried only a spec id. No test body changed.
- The shell denied `sed`, so the plan's marks were written with the edit tool, in more than one edit in some phases.
- The plan is not at fault anywhere I read; I edited no spec.
- Review leads of the plan, left as they are: the CLI-B12 synopsis does not list the new options, and the CLI-B12 and LOS-B8 sentences are over 500 characters on the base branch.
