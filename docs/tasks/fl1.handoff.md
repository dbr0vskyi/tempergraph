# Hand-off: fl1

## Problem

Three tests fail by chance: the check preview's state comparison, the run detail's calibrated timing and the package suite runner's durations. The change makes each prove the same thing without the clock or a database's side files. Discovery found no defect in the product.

## Gaps closed

- G1: `plugins/tempergraph/docs/specs/run-detail-reading.spec.md` (new: RDD-B32, RDD-B33, RDD-AC23, RDD-AC24; RDD-B6 and RDD-AC2 moved there from the detail spec, which had almost no room left under 30 KB)
- G2: `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` (new DUR-B24 and DUR-AC24; DUR-B4 and DUR-AC3 state the exception), linked from CHK-AC6 and RDD-B6
- G3: `plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md` (PTS-B7, PTS-AC7) already states it; unchanged

## Uncertainties closed

- U1: Answered: the run's own writer, not the preview. The preview opens no database (`plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py`, lines 110-156; `plugins/tempergraph/engine/src/tempergraph/cli/main.py`, lines 1236-1244). The run holds a writer open and invokes the graph with no durability argument (`plugins/tempergraph/engine/src/tempergraph/run/runner.py`, lines 453, 522, 633), so the library's default background save of what ran before a step can land while the step runs (`plugins/tempergraph/docs/research/fl1-who-writes-a-checkpoint-databases-side-files.rsrch.md`, F1 to F4; not reproduced). The preview test therefore compares files the run itself writes, and no preview defect follows.

## Changed documents

- `plugins/tempergraph/docs/specs/run-detail-reading.spec.md`: new
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md`: RDD-B6 and RDD-AC2 moved out; one `Does not own` row
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md`: DUR-B24 and DUR-AC24; DUR-B4 and DUR-AC3 reworded; one `Depends on` row
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-AC6 reworded; one `Depends on` row
- `plugins/tempergraph/docs/specs/README.md`: the new spec's line
- `plugins/tempergraph/docs/research/fl1-who-writes-a-checkpoint-databases-side-files.rsrch.md`: new

## Decisions

- The triage note lists no owner decision.
- A reader's side files are no state (DUR-B24): the log's index holds no database content and a reader may update it (research F5, F6), and DUR-B4 already opens a database that has a log in a way that uses the index. This is the call criterion 2 asks for.
- The detail's work bound is two counted rules: bytes read from the run log (RDD-B32), and interpreter instructions when the records that add nothing are doubled (RDD-B33). No ceiling per record is stated, because none can be measured in this step.
- The read-only rule and the two bounds are a spec of their own, split from the detail spec for its size.

## Architectural behaviours

- PNT-B1: met. No spec of the package changes; a changed test or fixture of the package must still name no spec, record, behaviour id or folder of a repository the workflow runs on.

## Inferred behaviours

- RDD-B32: "twice" is read from the code. The detail reads the log once (`plugins/tempergraph/engine/src/tempergraph/observe/detail.py`, lines 562-573); the status row reads it once more for a lost runner (`plugins/tempergraph/engine/src/tempergraph/durability/status.py`, lines 184-190; `plugins/tempergraph/engine/src/tempergraph/improve/lost.py`, lines 59-70) and only a bounded tail for a running thread (`plugins/tempergraph/engine/src/tempergraph/run/command_turn.py`, lines 363-376). Criterion 2 names no amount.
- RDD-B33: the ratio is discovery's. A record that names no item lands on its unit's open attempt with no scan (`plugins/tempergraph/engine/src/tempergraph/observe/detail.py`, lines 178-189 and 319-327). Not measured.

## Open questions

- None

## Left to the plan

- U2 (Detail): which tests of `plugins/temperspec-tgraph/tests/test_package_suite_runner.py` fail by chance, to be reproduced under load. Seen: PTS-AC7 counts 20 lines of phase `call` over real sleeps of 0.05 to 0.29 s (lines 156-166); two tests count worker prefixes (lines 81-90, 121-128); child runs have limits of 600 and 900 s (lines 43, 49).
- The slowest-tests list of pytest ranks phases, not tests (`docs/plans/s1.plan.md`, line 16): a test that gives the durations gives setup and teardown durations too. PTS-B7 is unchanged, since no criterion asks to change it.
- U3 (Detail): which forms count as a limit on measured seconds. A search by pattern, not exhaustive, finds upper limits in these engine test files: `test_calibration_case_intake.py`, `test_central_stats_forget.py`, `test_checks.py`, `test_command_turn_checks.py`, `test_command_turn_holds.py`, `test_command_turn_overlap.py`, `test_command_turn_runs.py`, `test_control.py`, `test_detached_cli.py`, `test_gate_normalising_step.py`, `test_launcher.py`, `test_outside_calls.py`, `test_repository_versions.py`, `test_reservations.py`, `test_workspace.py`, and calibrated ones in `test_detail.py` and `test_supervision_cost.py`. In the package's tests the matches were lower limits only.
- U3: SCO-AC4 (`plugins/tempergraph/docs/specs/supervision-cost.spec.md`, line 131) asks for a timed multiple, so changing `test_hook_failure_is_safe` needs SCO-AC4 reworded in the same change.
- U4 (Detail): repeating every changed test covers both readings of "the three".
- `plugins/tempergraph/engine/tests/conftest.py` (lines 190-195) reads the RDD-AC2 line of the detail spec and asserts "multiple" and "same process". The line has moved and says neither, so that test fails on this tree until the change updates it. `test_detail.py` also collects the helper tests of `conftest.py` through its import (lines 20-28), and `test_supervision_cost.py` still uses the helper.
- A comparison between two moments of a running attempt also sees what the run saves in between (research F3), so leaving out side files is not enough for the preview test: compare when the run writes nothing, or compare only what the preview could write.
- RDD-B32 and RDD-B33 say what the code does as read. A test that shows one broken is the real defect the task lets the change fix, with a change note.
- Placing a record that adds an attempt scans the attempts of its visit (`detail.py`, lines 168-189), so a visit with very many items costs more than linearly; RDD-B33 leaves such records out and no criterion asks about them.
- A read-only open picks its mode by whether the log exists (`checkpoint.py`, lines 53-55). If the writer closes in between, the open may create empty side files; whether it does was not checked (OVR-B15 says a read-only verb creates nothing).

## Reach

- `plugins/tempergraph/engine/src/tempergraph/observe/stop_document.py` (line 24): uses the detail's fold and reads.
- `plugins/tempergraph/engine/src/tempergraph/improve/local_report.py` (line 37): uses the detail's fold.
- `plugins/tempergraph/engine/src/tempergraph/cli/main.py` (lines 1105-1110): the verb that builds the detail.
- `plugins/tempergraph/engine/src/tempergraph/run/nodes.py` (lines 767-823): issues the preview's ticket and writes the records of its calls.
- `plugins/tempergraph/engine/src/tempergraph/run/runner.py` (lines 759-770): the reader of the run log that the lost-runner check calls.
- `plugins/tempergraph/engine/tests/test_read_only_contract.py` (lines 23-24): lists DUR-AC3 among the criteria a running test carries.

## Reading list

- `plugins/tempergraph/docs/specs/run-detail-reading.spec.md` [RDD-B6, RDD-B32, RDD-B33, RDD-AC2, RDD-AC23, RDD-AC24]: the detail's read-only rule and counted bounds.
- `plugins/tempergraph/docs/specs/durability-and-resume.spec.md` [DUR-B4, DUR-B24, DUR-AC3, DUR-AC24]: what a read may change.
- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` [CHK-B17, CHK-B7, CHK-AC6]: the preview's promise.
- `plugins/tempergraph/docs/research/fl1-who-writes-a-checkpoint-databases-side-files.rsrch.md` [F1 to F7]: why the preview test sees files the run writes.
- `plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md` [PTS-B7, PTS-AC7]: what the runner's list must show.
- `plugins/tempergraph/engine/tests/test_self_check.py` [lines 47-115]: the preview stand-in and the state comparison to change.
- `plugins/tempergraph/engine/tests/conftest.py` [lines 129-197]: the tree hash, the calibration helper and the test of the RDD-AC2 line.
- `plugins/tempergraph/engine/tests/test_detail.py` [lines 20-44, 333-455]: the fixtures and the timed tests.
- `plugins/tempergraph/engine/tests/test_lost_runner.py` [lines 63-67]: the lost-runner fixture for RDD-AC23.
- `plugins/tempergraph/engine/tests/test_durability.py` [lines 73-99]: the hash tests of DUR-AC3.
- `plugins/tempergraph/engine/tests/test_supervision_cost.py` [lines 283-340]: the other calibrated timing test.
- `plugins/temperspec-tgraph/tests/test_package_suite_runner.py` [lines 20-62, 150-166]: the scratch starts and the durations test.
- `plugins/temperspec-tgraph/tests/conftest.py` [lines 40-80]: how workers are chosen; no hook sets durations.
- `plugins/temperspec-tgraph/pytest.ini` [lines 8-10]: where `--durations=20` is set.
- `plugins/tempergraph/engine/src/tempergraph/run/selfcheck.py` [lines 32-55, 82-91, 110-156]: the ticket and what a preview writes.
- `plugins/tempergraph/engine/src/tempergraph/durability/checkpoint.py` [lines 30-61]: the writer and read-only openers.
- `plugins/tempergraph/engine/src/tempergraph/observe/detail.py` [lines 168-189, 551-575]: placing a record and reading the log.
- `plugins/tempergraph/engine/src/tempergraph/durability/status.py` [lines 162-190]: the status row the detail reads first.
