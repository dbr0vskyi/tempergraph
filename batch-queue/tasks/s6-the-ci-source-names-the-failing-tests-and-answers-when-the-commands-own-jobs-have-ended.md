The CI source tells a run which tests failed, and answers as soon as the jobs that run the asked command have ended, so that a suite that failed in CI is settled by its test names and a run does not wait for jobs that are not its own (follow-up of `s4`, `s5` and `fr1`; issues: #698)

Ready (2026-12-24), small, one run, target 15 USD. REPOSITORY only: `.github/ci-suite-source.py`, `.github/workflows/ci.yml` only if a name cannot be read otherwise, their tests and the guide's section. No engine or package source changes.

Start note (operator, 2026-12-24; written by an agent, no decision of the owner is quoted). The program takes a suite's result from this repository's CI. A failing answer holds one line per job and no test, so the code gate cannot compare it by name and runs the whole suite at the base commit on the machine. And it waits for the whole CI run (up to 45 minutes) though it reads only the jobs of the asked command: the slowest job is the package suite, which an engine run does not need. This run edits the program it would itself use, so it takes its own suites from the machine. No stop is expected.

Known to bear on it, read before the plan: `.github/ci-suite-source.py` and its tests, `.github/workflows/ci.yml`, `tempergraph.commands.json` (`outside_sources`, `test_file_failures`), `plugins/tempergraph/docs/specs/outside-command-results.spec.md` (OCR-B9 to OCR-B18: the form of an answer, its scrubbing) and `outside-source-origin.spec.md` (read only), `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` as `fr1` leaves it (how names are read from an answer), the guide `running-workflows.guide.md` (the section on the CI source), and the notes `docs/tasks/s4.report.md`, `docs/tasks/s5.handoff.md`.

## Acceptance criteria

1. A failing answer carries, beside its job lines, the lines of the failed jobs' logs that name a failing test in the form the repository's declared reading finds (`FAILED <test id>`), each once, in the order of the jobs and then of the log, with nothing else of the log: no assertion text, no path outside the repository, no environment line. Test names are written so that the same test has the same name in an answer of the machine.
2. When a failed job's log cannot be read, or names no failing test, the answer says so in one closed word per job and stays a failing answer as today.
3. The answer is given when every job that runs the asked command has ended, while other jobs of the CI run still work; the rules of trust do not change (the workflow file byte for byte, the commit, the event, a cancelled or missing job is no answer).
4. The program still removes the ref it made and leaves a CI run it started running to its end or ended as the specification of today says; the guide says which and why.
5. Tests, without a network, with a stand-in code host: two failed shards with three names and one repeated; a failed job with no readable log; a log that holds a planted secret-like line and an assertion text (neither is in the answer); the command's jobs ended with another job still running (answers at once); one of its own jobs still running (waits); every existing test unchanged or its change explained. Each new test fails at the base.
6. Checked once for real at the landing review, not by a step: a commit with one deliberately failing test on a side branch, asked through the program, answers with that test's name.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base.

Version and notes: repository tooling only, no change note.

Verify: the repository's declared commands for the engine (the CI source's tests live in the engine's test folder), each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check` on the changed Python files; `python .github/check-versions.py` against the run's base, as CI runs it.

Must not run beside: a run that edits `.github/ci-suite-source.py` or `ci.yml`. `fr1` and `tel2` have landed. `ob1` (finished, landing) reads the source's answer from the engine side and edits no file of this run. This run edits the program the engine would call for its own suites; the engine then leaves those calls `source program changed` and runs the suites on the machine (OSO-B4), so no setting is needed for it.
