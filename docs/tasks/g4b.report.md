# Code report: g4b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_command_limit_from_recorded_durations.py::test_clrd_ac1_a_command_recorded_near_or_over_the_limit_is_given_one_and_a_quarter_of_it` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_command_limit_from_recorded_durations.py::test_clrd_ac2_a_series_of_growing_runs_is_never_ended_at_a_limit_nobody_raised` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_command_limit_from_recorded_durations.py::test_clrd_ac3_a_hanging_command_is_ended_at_the_ceiling_times_the_limit` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_command_limit_from_recorded_durations.py::test_clrd_ac7_a_longer_limit_fails_a_failing_exit_and_a_hang_still_pauses` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_command_limit_reading.py::test_clrd_ac9_config_show_prints_the_limit_the_longest_recorded_run_and_a_notice` |

The Note of AC 4 names the test that runs a gate's check and shows that a longer limit does not loosen the failing exit. The row and check-record numbers of the same criterion are carried by `test_clrd_ac6_*` in the same file (see Verification).

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_command_limit_from_recorded_durations.py tests/test_command_limit_reading.py tests/test_command_killed.py tests/test_command_turn_worker.py tests/test_checks.py tests/test_settings.py tests/test_commands_left_to_the_gate.py tests/test_command_turn_checks.py tests/test_source_rules.py tests/test_check_time_limit.py tests/test_long_command_rule.py tests/test_killed_command_facts.py tests/test_base_head.py tests/test_own_base.py tests/test_finished_command_rows.py`: the phases' own runs showed: phase 1, a subset of `test_command_limit_from_recorded_durations.py` (8 passed, the criterion-3 and context tests); phase 2, the whole of `test_command_limit_from_recorded_durations.py` (31 passed); phase 3, the same file with `-n 0` (31 passed); phase 4, the same file (31 passed, including the five clrd_ac6 tests); phase 5, `test_command_limit_reading.py` and `test_command_limit_from_recorded_durations.py` (40 passed). The other files in this command were not run by any phase; the final preview run is the evidence for them.
- `cd plugins/tempergraph/engine && ruff check src tests`: phase 2 ran `ruff check` on `recorded.py`, `checks.py`, `check_worker.py`, `nodes.py` and the new test file (passed); phase 5 ran it on the five files it changed (passed). Not run over the whole tree in this visit.
- `cd plugins/tempergraph/engine && mypy`: not run by any phase; the final preview run is the evidence.

## Deviations

- Phase 1, row 1.2 and its phase run: the phase ran a subset filter of `tests/test_command_limit_from_recorded_durations.py` (`-k "clrd_ac3 or ac2_the_context"`, 8 passed) instead of the whole file. The rows' tests in the later phases were not run in phase 1.
- Phases 3 and 4: the tests for rows 3.1-3.8 and 4.1-4.2 and the source for rows 3.9-3.13 and 4.3-4.6 were already in the tree from an earlier visit. No test was seen failing before its code, so the test-first order (plan rule, step 3) was not observed in these visits; the code was checked against the rows instead.
- Phase 5: rows 5.1 and 5.3-5.5 had no Completed cell, so their marks were added as new trailing cells. `run --check` gives `command_limits` only on its ok path; refusals and `needs` carry none, since no row names them. RST-B31 names the table of run settings, not the members of its output, so it is not made false.
- Phase 3, step 7 (spec search for outward names): not run in phase 3. Run in this visit as a search by term, not a file-by-file walk: the outward names of the changed source files (`limit_s`, `gate's limit`, `check_timeout_s`, `config show`, `run --check`, `retry`, `command_runs.jsonl`) were searched in `plugins/tempergraph/docs/specs/` (the monitor's specs were not read for these terms in this visit), and the behaviours found outside the plan's front matter were read:
  - CHK-B12 (`plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`, line 64): "limit it to `min(timeout_s, deadline_s)`". A command given more seconds than what remained (CLRD-B1, CLRD-B4) moves its check's deadline, so this sentence is no longer true for those commands. The plan at fault: the plan's row for CHK-B12 is absent (the plan says "CHK-B12 and CHK-B16 are not edited (no room, per the hand-off)"). The code follows CLRD-B1 and does not bend to CHK-B12. Owner decision needed on whether CHK-B12 is edited in a later change.
  - CHK-B16 (same file, line 130): "bound the whole check by the gate's check limit; and end the worker and its process tree at the limit plus 30 s". The worker's end now moves by the seconds a command is given beyond what remained (R7, row 3.14). The same plan-at-fault finding applies; the code follows CLRD-B4.
  - KIL-B9 and check-time-limit's scenario at line 77 already name the exception ("more seconds only as CLRD-B1 says"); no edit needed.
  - `commands-left-to-the-gate.spec.md` LTG-B1 and `command-turns.spec.md` TRN-B25 and LTG-B8 are read against the gate's limit by row 3.10 and CLRD-B9; the plan's discovery already changed their rows; no further edit.
- Phase 6, row 6.1: the guide's `command_killed` row was edited in place (one sentence for `command_limits`). The guide's other text and exit codes are unchanged.
- Specs not edited: none of the specs in the plan's front matter was edited in this visit (the discovery visit changed their rows, as the plan states).
- Rows not marked: none. Every row of the plan has its completed mark.
