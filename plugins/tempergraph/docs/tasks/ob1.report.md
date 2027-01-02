# Code report: ob1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac2_the_seconds_given_are_the_usual_time_at_most_the_bound_whatever_the_recorded_duration` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac2_the_seconds_given_are_the_usual_time_at_most_the_bound_whatever_the_recorded_duration` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_cut_print.py::test_oss_ac5_logs_check_prints_the_cut_line_beside_the_output_of_the_command` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac3_a_call_the_limit_leaves_no_room_for_is_not_asked_and_spends_nothing` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_the_spec_is_sound_in_form` |

AC 3 is proved from the start of a run to the printed line: the print test starts three whole runs (`start`) with a stand-in executor and a stand-in source, one whose source never answers and has no usual time known, one whose source answers, and one cut again with the usual time the answer made, and reads each back through `tempergraph logs <thread> --kind check`. `plugins/tempergraph/engine/tests/test_outside_cut_call.py::test_oss_ac4_a_call_cut_at_its_bound_holds_three_numbers_and_writes_a_note_line` (tagged AC 3) checks the note file itself beside the run, the stored row and the entry.

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: the phases ran only the files their rows name (`-n 0`): phase 1 `test_outside_source_seconds.py`, `test_outside_answer.py`, `test_outside_isolation.py`, `test_outside_fallback.py`, `test_outside_wait_records.py`, `test_outside_fields.py` all passed; phase 2 `test_outside_fields.py` and `test_outside_cut_call.py` 14 passed; phase 3 `test_outside_cut_print.py` 1 passed. The full suite is run by the preview and the gate.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean after phase 1; the final run is the preview's.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 1; the final run is the preview's.

## Deviations

- Rows 1.1 to 3.2 are built and marked 2027-01-02, and the plan's status is `completed`.
- A file no row names changed: `tests/test_outside_canary.py`. The gate's full suite failed `test_ocr_ac12_a_key_in_an_answer_reaches_no_kept_or_published_place`: its check had `check_timeout_s=60` and a source with `bound_s` 60, and under OSS-B2 the seconds left less the minimum start are below 60, so the call was left `not asked` and the source never started. The fixture now gives the check 120 s; the test's assertions are unchanged. I ran the other outside test files no row names (`test_outside_base`, `_calls`, `_declaration`, `_folders`, `_guards`, `_neutral`, `_off`, `_origin`, `_probe`, `_tied_key`, `test_command_commit_tie`, `test_status_lines_waits`, `test_ci_suite_source_*`, and `plugins/temperspec-tgraph/tests/test_failing_test_outside_answer.py`); they pass.
- Small addition inside a named file: `run/checks.py` gets a `CheckContext.usual_s` method, because the local name `recorded` shadows the module inside `_run_here`.
- The changelog entry is `E0.14.0-21`, the next unused id after `-20`. No phase ran the changelog's own tests, since no row names them. The first preview run found its `line` over 25 words and 200 characters (`tests/test_version_places.py`, `tests/test_release_content.py`), and I shortened the `line` to 24 words.
- The first preview run also found three ruff errors: SIM105 in `run/outside.py` (now `contextlib.suppress(OSError)`, same behaviour) and SIM300 in `tests/test_outside_cut_call.py` (comparisons turned around, same meaning). Both files were already named by rows 2.3 and 2.2.
- The preview found that the first print test (`test_outside_cut_print.py`) passed without the change, because it wrote the note file by hand and `logs` already prints every file of the check's folder. It now starts whole runs and reads them through `logs`, so it fails without the change.
- Specs read beyond the plan's front matter: searched `plugins/tempergraph/docs/specs/` for `outside_reason`, `TEMPERGRAPH_OUTSIDE_SECONDS`, `usual_s`, `used_s` and `outside.note`. The only other hits were `real-run-tryouts.spec.md` and `tryout-ends.spec.md`, where `used_s` is a substring of `refused_setting`; no behaviour there concerns outside sources, so none is made false.
