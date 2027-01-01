# Code report: ob1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac2_the_seconds_given_are_the_usual_time_at_most_the_bound_whatever_the_recorded_duration` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac2_the_seconds_given_are_the_usual_time_at_most_the_bound_whatever_the_recorded_duration` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_cut_print.py::test_oss_ac5_logs_check_prints_the_cut_line_beside_the_output_of_the_command` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac3_a_call_the_limit_leaves_no_room_for_is_not_asked_and_spends_nothing` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_the_spec_is_sound_in_form` |

AC 3 is proved in two halves. The print test starts at `tempergraph logs <thread> --kind check` and reads a note file it writes by hand, so on its own it proves only the print. The write is proved by `plugins/tempergraph/engine/tests/test_outside_cut_call.py::test_oss_ac4_a_call_cut_at_its_bound_holds_three_numbers_and_writes_a_note_line` (tagged AC 3), which runs a stand-in source that never answers through `ctx.run` and checks the run, the stored row, the entry and the `<n>.outside.note` file. No single test runs from the cut call to the printed line.

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: the phases ran only the files their rows name (`-n 0`): phase 1 `test_outside_source_seconds.py`, `test_outside_answer.py`, `test_outside_isolation.py`, `test_outside_fallback.py`, `test_outside_wait_records.py`, `test_outside_fields.py` all passed; phase 2 `test_outside_fields.py` and `test_outside_cut_call.py` 14 passed; phase 3 `test_outside_cut_print.py` 1 passed. The full suite is run by the preview and the gate.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean after phase 1; the final run is the preview's.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 1; the final run is the preview's.

## Deviations

- None. Rows 1.1 to 3.2 are built and marked 2027-01-02, and the plan's status is `completed`.
- Small addition inside a named file: `run/checks.py` gets a `CheckContext.usual_s` method, because the local name `recorded` shadows the module inside `_run_here`.
- The changelog entry is `E0.14.0-21`, the next unused id after `-20`. No phase ran the changelog's own tests, since no row names them. The first preview run found its `line` over 25 words and 200 characters (`tests/test_version_places.py`, `tests/test_release_content.py`), and I shortened the `line` to 24 words.
- The first preview run also found three ruff errors: SIM105 in `run/outside.py` (now `contextlib.suppress(OSError)`, same behaviour) and SIM300 in `tests/test_outside_cut_call.py` (comparisons turned around, same meaning). Both files were already named by rows 2.3 and 2.2.
- Specs read beyond the plan's front matter: searched `plugins/tempergraph/docs/specs/` for `outside_reason`, `TEMPERGRAPH_OUTSIDE_SECONDS`, `usual_s`, `used_s` and `outside.note`. The only other hits were `real-run-tryouts.spec.md` and `tryout-ends.spec.md`, where `used_s` is a substring of `refused_setting`; no behaviour there concerns outside sources, so none is made false.
