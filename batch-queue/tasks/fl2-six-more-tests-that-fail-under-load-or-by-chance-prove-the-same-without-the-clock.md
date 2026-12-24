Six more tests that fail under load or by chance prove the same thing without depending on the clock, so that a random red never sends a run back (second set after `fl1`; issues: none filed)

Ready (2026-12-24), small, one run, target 15 USD. TESTS ONLY, `plugins/tempergraph/engine/tests`, unless one of them turns out to show a real defect: then the defect is fixed, spec first, and the report says so.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). `fl1` changed three such tests and left a form to follow (work is counted, durations are given by the test; read its report `plugins/tempergraph/docs/tasks/fl1.report.md`). The tests below failed since then in runs whose change has nothing to do with them, and one in the CI of the release commit's successor on `main`. Do not raise a limit until it stops failing and do not mark a test as allowed to fail: find what each depends on and remove that. No stop is expected.

## Measured (2026-12-24)

- `test_command_run_overlay.py::test_cro_ac4_the_checkout_is_gone_after_a_check_raises_or_is_ended`: failed three times in one day in two runs, in one of them at the base commit too. `seen.txt` does not exist: the worker reaches its limit of 8 s before the check inside it has made the checkout.
- `test_command_limit_from_recorded_durations.py`: `test_clrd_ac6_a_check_gives_longer_limits_in_order_with_no_argument_text` looks for the text `0.1` in a JSON that also holds measured numbers, and fails when one of them is `10.125`; `test_clrd_ac6_a_check_whose_commands_got_what_remained_has_no_longer_limits` (four runs) and `test_clrd_ac10_a_command_recorded_at_seven_tenths_is_configured` depend on a gate limit of a few seconds that a loaded machine passes.
- `test_launcher.py::test_graceful_stop_still_running_is_killed`: the stop is requested 0.3 s after the start, before the child process has set its signal handling on a loaded machine; the child ends at once and nothing is killed.
- `test_supervision_cost.py::test_hook_failure_is_safe[usage]`: 0.800 s of work against a calibration of 0.157 s, 5.1 times, over 5 (CI of `main`, 2026-12-24).
- `test_package_cases.py::test_the_cases_of_each_package_hold_the_tests_of_its_whole_folder` (three runs): a collection in a child process reaches its time limit under load.
- What one such failure costs: an attempt of a step and, on the operator's machine, up to 2.6 hours of suite.

## Acceptance criteria

1. For each of the six (the two of `test_command_limit_from_recorded_durations.py` that depend on a limit count as one) the report says what it depended on, shown by making the old form fail on purpose (an injected delay, a chosen number, a child that starts late), and that the new form passes under the same.
2. What each test proves stays proved, in the words of the criterion id it carries: the checkout existed while the worker ran and is gone after it was ended; longer limits hold no argument text, whatever numbers stand beside it; a check whose commands got what remained has no longer limits; a command recorded at 0.7 of the limit reads `configured`; a child that ignores the stop is killed after the grace; a hook whose write fails costs no more WORK than a stated amount; a package's cases hold the tests of its whole folder.
3. A test that has to wait for another process waits for a sign from it (a file, a line, a handshake) and never for a number of seconds, with one generous outer limit that only a hang reaches.
4. A search of the engine's test folder for the same dependencies (a text search for a number in a document that also holds measured numbers; a stop sent after a fixed delay; a limit of a few seconds around a child process whose start is not awaited; a factor over a calibration) lists the other places; those that can fail the same way are changed too, or named with the reason why they cannot.
5. No assertion is dropped or weakened without the report naming it and saying what proves the same now.

No criterion asks for a repeated or whole-suite measurement: the repeats are made in CI at the landing review.

Version and notes: tests only need no change note; if engine source changes, one note of kind `fixed` in `plugins/tempergraph/engine/src/tempergraph/data/changelog/0.14.0.json`, next free id at the run's base.

Verify: the repository's declared commands for the engine (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

Must not run beside: a run that edits the named test files.
