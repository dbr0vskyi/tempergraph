# Review: TASK-44

## Findings

1. `tests/test_details.py:5` not blocking: the shared fixtures file defines the timing helper's three tests, and this import with its suppression comment exists just to have the runner pick them up; they would sit more naturally in a test file of their own.
2. `tests/test_hook_cost.py:11` not blocking: `broken_run` is timed together with one additional call (damaged payload) and with the patching of the writer; the calibration contains neither. A busy machine might still push the ratio past four.
3. `docs/plans/observability.plan.md:11` not blocking: this row keeps the wording "under 250 ms" for a 4 000-record log, although the criterion behind the test now speaks of a multiple of the parse time; a plan records what was planned, so that may be acceptable, but row and criterion no longer read alike.

## Earlier review

1. `tests/test_hook_cost.py:6` blocking: `baseline_run` performs the calibration with the real hooks, and it uses the very home folder, session and transcript in which the failure gets injected afterwards. Its final hook stores how far the transcript has been read. The failing run starts reading from that position, which is the end; the usage reader sees no new entry and leaves before the patched writer is ever called. No failure is raised, both runs execute identical work, and their ratio is fine regardless of how expensive the failing path really is. Criterion 2 remains unproven. A separate home folder for the calibration, or clearing the stored position before the second run, would repair the test. Visit: built
2. `tests/test_hook_cost.py:11` not blocking: `broken_run` includes an extra hook call (the one with the damaged payload) that the calibration lacks, and the calibration is the cold first run. Unequal work is being compared, and at tens of milliseconds a factor of four may wobble on a loaded machine.
3. `tests/test_details.py:5` not blocking: three helper tests are pulled in by this import purely so that they get collected, and one suppression comment on its opening line is supposed to cover the whole multi-line statement. A linter can still flag the names on the lines below and fail the lint step. A dedicated test file for the helper would need neither trick.
4. `tests/test_details.py:11` not blocking: next to `SLOW_FACTOR` a comment asserts that a quiet machine needs "roughly 2.5 times". Its origin is recorded in no test and no document, and with the constant at 6.0 the margin above that figure is only about 2.4-fold.
