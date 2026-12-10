# Code report: r3e

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_command_run_reuse.py::test_a_change_at_a_left_out_path_is_answered_from_the_store` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_command_run_reuse.py::test_two_threads_of_one_workflow_do_not_share_a_stored_run` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_check_at_base.py::test_a_run_at_the_base_is_shared_by_the_units_of_a_thread` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_check_record_commands.py::test_crr_ac4_the_record_lists_each_command_with_its_state_in_order` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_stop_document.py::test_std_ac20_a_real_pause_after_a_check_with_a_run_and_a_reused_command_counts_them` |

## Verification

The four phases were built by their own sessions; each ran only the test files its rows name, as plain commands:

- Phase 1: `tests/test_command_run_reuse.py` (16 new tests), `tests/test_reuse_key_content.py`, `tests/test_command_killed.py`, `tests/test_commands_left_to_the_gate.py`: all passed.
- Phase 2: `tests/test_check_at_base.py`: 16 passed. The new tests failed first because the base key still held the unit and the visit.
- Phase 3: `tests/test_check_record_commands.py`: 4 passed, plus `ruff check` on the changed files. `mypy` and the other test files were not run in that phase.
- Phase 4: `tests/test_detail.py`, `tests/test_stop_document.py`, `tests/test_release_content.py`: all passed. The new tests failed first with `KeyError: 'commands'`.

The preview (`tempergraph self-check`) ran `ruff check src tests` and `mypy` and listed no failure. It left both `python -m pytest` commands of the plan to the gate, so their result is the gate's; only the phases' own runs above were seen by this step. The preview also listed non-failing leads: tests that write a `runs.jsonl` row by hand. They are the must-fail fixtures of CRR-AC2 (a stored row with `finished` false, one with an exit code that is never reused, one killed at its limit), shapes the real run cannot be made to store on demand; each other test of the change goes through `CheckContext.run`, `start` or `detail`.

Specs read for the check of statements the change might make false, beyond the plan's four: `run-events.spec.md` (EVT-B12 lists the `check` record's fields without closing the set, and already omits `reason` and `longer_limits`; the new keys are additive), `killed-commands.spec.md` (KIL-B3, KIL-B22: a killed or unfinished row is still never returned), `commands-left-to-the-gate.spec.md` (its base-run line points at CHK-B20), the older decision record on a run at the base (it already carries a pointer to the widening record). No behaviour was found false.

## Deviations

- Row 1.6: the plan says `_stored` already refuses a run that did not finish. It did not (it set `finished=True` on every row it returned). A refusal of a row whose `finished` is false was added to `_stored` in `checks.py` (the file of rows 1.5 and 1.6) so that the must-fail fixture of CRR-AC2 can pass. This is the one place where the plan misstated the code.
- Row 3.3: besides `command_entries`, a helper `command_fields(runs)` was added to `checks.py`; it wraps `command_entries` and returns the three keys, or `{}` when the check asked for no command. `nodes.py` (rows 3.4 and 3.5) calls the helper and not `command_entries` directly.
- Row 3.1 and 3.2 tests: a check that "does not start for lack of time" uses `min_start_s=10**9`; the same-digest case uses the states run, run, killed, run, because a killed command cannot appear in an all-started list and the digest ignores states. The check code in the test reads its command list from the environment variable `CRC_PLAN`, because a check may run in a worker.
- Row 4.6: the `line` of entry `E0.12.0-21` was shortened to stay within the 25-word limit that `tests/test_release_content.py` enforces.
- Marks: phase 2's marks were written in four small plan edits and not one.
- Join visit after a gate finding (`ts-code-named`): the named tests of AC 1 to AC 4 carried only spec ids (`CRR-AC2`, `CHK-AC9`). Each now has `AC <n>` in its comment (`test_a_change_at_a_left_out_path_is_answered_from_the_store`, `test_two_threads_of_one_workflow_do_not_share_a_stored_run`, `test_a_run_at_the_base_is_shared_by_the_units_of_a_thread`, `test_crr_ac4_the_record_lists_each_command_with_its_state_in_order`). No assertion changed; the three test files are the ones rows 1.1, 2.1 and 3.1 name.
- Join visit after the independent review's blocking finding (`checks.py` line 237 and the at-base paths): a command that did not start was built with no prefix and no folder, so for a command with a folder (`cd sub && git status`) the digest of a check where it did not start differed from the digest where it ran or was reused (CRR-B7). In `checks.py` every not-started `CommandRun` of a resolved command now holds `prefix=cmd.prefix` and `cwd=cmd.cwd or None`: the no-time case of `_run_here`, the python-path refusal in `run`, and the at-base cases (no time, no base commit, folder missing at the base, checkout failure, python path outside the base checkout) through a new static helper `CheckContext._unstarted`. The new test `test_crr_ac4_a_command_with_a_folder_keeps_its_digest_and_entry_fields_when_it_does_not_start` in `tests/test_check_record_commands.py` (row 3.1's file) failed first (`('', None) == ('git', 'sub')`) and passes; `tests/test_check_at_base.py` still passes (21 tests of the two files, `-n 0`) and `ruff check` on both changed files is clean. The command a string cannot resolve (a refusal) still has no prefix or folder, as it has none to give.
- No row is left unmarked. No `UPSTREAM`.
