# Triage: fl1

## Task

Source: `batch-queue/tasks/fl1-three-tests-that-fail-by-chance-prove-the-same-without-depending-on-time-or-on-a-databases-side-files.md`. Three tests that fail by chance (a check preview's state comparison, the run detail's timing, the package suite runner's durations) are changed to prove the same thing without depending on the clock or on a database's side files. Tests only, unless one shows a real defect, which is then fixed spec first.

## Acceptance criteria

1. For each test the report says what it depended on, shown by making it fail on purpose (load, an injected delay, a side file written at the wrong moment), and that the new form passes under the same.
2. What each test proves stays proved: the preview still writes no state (whether a side file that a reader of the database leaves behind counts as state is decided from the specification and said there if it is silent); reading the detail still changes nothing and does not grow with the log beyond a stated amount of WORK, counted and not timed; the suite runner's list still names the slowest tests with their seconds, on durations the test gives it.
3. The three pass 50 times in a row in each of: alone; beside a process that takes every core. The report gives the numbers. (These repeats are made once by the step on these tests alone, not by the suite.)
4. A search of both test folders for the same two dependencies (a limit on measured seconds; a comparison of a folder that holds an open database) lists the other places; those that can fail the same way are changed too, or named with the reason why they cannot.

## Intent

- Goal: a red result in the repository's CI means a change is wrong, so that a sound change does not cost a live run an attempt or a landing another round of CI
- In scope: the three named tests; other places in `plugins/tempergraph/engine/tests` and `plugins/temperspec-tgraph/tests` with the same two dependencies; the spec lines that criterion 2 needs; a fix of a real defect if one of the tests shows one, with its change note
- Out of scope: raising a time limit until a test stops failing; marking a test as allowed to fail or rerunning it automatically; other causes of flaky tests; changes to the CI workflow; a change note or version bump when no defect is fixed
- Assumptions:
  - A1: the task's "fails-on-the-base proof is criterion 1" means the old form of each test failing under the injected cause is the only base proof needed. If wrong: a further proof is asked for at the code gate and the report lacks it
  - A2: the 50 repeats and the deliberate failures are one-off evidence for the report and add no tooling to the repository. If wrong: a repeat or load harness is missing from the change

## Existing documents

- `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md`: CHK-B17, CHK-B7 and CHK-AC6 say a preview writes no state; they do not say whether a database's side files are state
- `plugins/tempergraph/docs/specs/run-detail-document.spec.md`: RDD-B6 says reading leaves the state root's file hashes and sizes as the run wrote them; RDD-AC2 bounds the build by a multiple of a parse time, timed
- `plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md`: PTS-B7 and PTS-AC7 say a run lists the 20 slowest tests with their seconds
- `plugins/tempergraph/docs/specs/test-suite.spec.md`: the engine's own suite; a search for timing, side file and flaky terms found nothing

## Architectural behaviours

- PNT-B1: meets. A changed test or fixture of the temperspec package names no spec, record, behaviour id or folder of a repository the workflow runs on, and no criterion asks for one

## Uncertainties

- U1 existing behaviour: which process writes the `demo.sqlite-wal` and `demo.sqlite-shm` changes seen between the two hashes, the run's own open checkpoint database or the preview reading it? Shapes whether the preview test only compares the wrong files or shows a defect in the preview that needs a fix and a spec change. Route: code
- U2 failures: what in `tests/test_package_suite_runner.py` fails by chance? The task says assertions on durations and names the slowest-tests test "among them", while that test counts 20 listed lines over real sleeps and other tests of the file count worker prefixes. Detail of which tests of the file are changed, to be settled by reproducing each failure under load. Route: plan
- U3 limits: which forms count as "a limit on measured seconds" in criterion 4 (upper bounds only, or also lower bounds and child-process timeouts), and what makes a place one that "can fail the same way"? Detail of the search and of the list in the report. Route: plan
- U4 scope: in criterion 3, are "the three" the three named test functions or also every other test changed in the third file and under criterion 4? Detail of which tests are repeated; repeating each changed test covers both readings. Route: plan

## Gaps

- G1 spec update: the cost bound of building the run detail as the log grows. `plugins/tempergraph/docs/specs/run-detail-document.spec.md` owns it and RDD-AC2 states it as a multiple of a timed parse, while criterion 2 asks for a stated amount of counted work; no behaviour or criterion of the specs states a counted bound. Findable
- G2 spec update: whether a side file that a reader of a state database leaves behind counts as a change of state, for a read that promises to write no state. `plugins/tempergraph/docs/specs/check-contract-and-command-runs.spec.md` owns the preview's promise (CHK-B17, CHK-AC6) and is silent on it; `run-detail-document.spec.md` (RDD-B6) makes the same kind of promise for the detail. Searched the engine's specs for "side file", "sqlite-wal", "-shm": nothing. Findable
- G3 spec update: the list of the slowest tests with their seconds at the end of a suite run. `plugins/temperspec-tgraph/docs/specs/package-test-suite.spec.md` states it. Covered by PTS-B7 and PTS-AC7

## Owner decisions

None

## Route

- Deliver: code
- Route: discovery
