The whole suite of a workflow package of this repository can be answered by its CI, as the engine's and the site's suites are, so that a change of a package no longer waits hours for the one test turn of the machine (issues: none filed)

Ready (2026-12-23), small, one run, target 15 USD. REPOSITORY: `.github/`, the tests that hold its programs to the workflow file, and the two documents that describe them. No engine source, no package source.

Start note (operator, 2026-12-23). The source program `.github/ci-suite-source.py` answers a whole-suite command only when a CI job runs that command's tests as the machine runs them. Its table says why a package's command is not in it: the CI runs a package's tests only inside the engine suite, one process for each test file, without the package's own options and with only its own folder on the Python path. That reason was right and stays the rule: this task does not relax it, it adds jobs that DO run the package's command as the machine runs it, and only then adds the command to the table. If a criterion cannot be met without weakening the rule that a "passed" comes only from a job that ran every test of that command on that commit, the run stops and asks. No other stop is expected.

Known to bear on it, read before the plan: `.github/ci-suite-source.py` (the table `SUITES` and the comment above it, `Suite.alone`, `classify`), `.github/workflows/ci.yml` (the jobs `suite`, `engine`, `site`; what runs on a dispatch, on a push and on a pull request), `tempergraph.commands.json` (`python_path`, `test_file_commands`, `outside_sources`), the packages' `pytest.ini` files, the engine's `conftest.py` (`--shard`, and the test that proves the shares a partition), the tests `plugins/tempergraph/engine/tests/test_ci_suite_source_*.py`, `outside-command-results.spec.md` (what an outside answer must prove), `CONTRIBUTING.md` and the guide paragraph on outside sources.

## Measured (the operator's machine, 2026-12-23, all stored runs)

- The whole suite of the largest package ran 86 times on the machine: 56.7 hours, 39.6 minutes each. After the engine's suite (245 runs, 172 hours, now answered by the CI) it is the largest user of the one test turn.
- The engine's suite was answered by the CI on real runs tonight: one answer in 26 minutes, with the machine free meanwhile. The same run then queued for the package's suite behind two other runs.
- The two small packages' suites take under 20 seconds each.

## Acceptance criteria

1. The CI runs a package's command as it is run on the machine: for each package whose whole-suite command stands in `tempergraph.commands.json`, a job (or shares of one) runs `python -m pytest` in the package's folder with the package's own options, the Python path that file declares and the same installed dependencies the machine's command needs, on the Python versions the engine's suite uses. A test of the repository compares the workflow file with `tempergraph.commands.json` and fails when a declared package command has no job, when a job's folder, options or path differ, or when a job for a package's command is left behind after the command was removed.
2. If the jobs are shares, every test runs in exactly one share, proved by a test as it is proved for the engine's suite; if one job is fast enough (state the time measured on the CI from the run's own ask, or an estimate marked as one), shares are not added.
3. The table answers for those commands and no other: each package command maps to its own jobs, and a job that runs only that command's tests is marked so. "Passed" is given only when every job of the command succeeded for exactly that commit; a job that is skipped, cancelled, missing or for another commit gives the fail-safe word it gives today. The comment above the table is corrected to say what is now true.
4. A failure is the command's own failure: a red package job answers "failed" for that package's command with the summary form the declared `test_file_failures` pattern reads, and never for another package or for the engine's suite. A red engine job says nothing about a package's command.
5. The new jobs run where the program needs them (the event the program asks for) and on pull requests; the release and tag jobs are unchanged; a change that touches no package pays for them no more than the existing jobs do for theirs. The report says how many job-minutes one CI run gains.
6. Tests, model-free, with the stand-in host the existing tests use, each failing at the base: each package command answered passed, failed, and by each fail-safe word; the drift test of criterion 1 with a missing job, a different option and a leftover job; the engine's and the site's answers unchanged.
7. `CONTRIBUTING.md` and the guide paragraph say which suites the CI answers and that the machine still runs any other command.

The fails-on-the-base proof is made at the landing review; no criterion asks a step to run a test at the base. No step pushes, dispatches a workflow or calls the code host.

Version and notes: nothing a user of the engine gets changes. A change note only if `python .github/check-versions.py --base origin/main --head HEAD` asks for one.

Verify: the repository's declared commands for the folders the change touches (`tempergraph.commands.json`), and `python .github/check-versions.py --base origin/main --head HEAD`.

## Proposed design (not binding)

- One job `packages` with a matrix over the package folders and the Python versions, installed as the `suite` job is, the path set from the declared list.
- One `Suite` row for each package with `alone=True`.

## Out of scope

The program's way of asking, waiting and proving; the engine's behaviour on outside results; the content or speed of any suite; test files of single tests, which stay on the machine.

Likely files: `.github/workflows/ci.yml`, `.github/ci-suite-source.py`, `plugins/tempergraph/engine/tests/test_ci_suite_source_*.py`, `CONTRIBUTING.md`, the guide.

Must not run beside: a run that edits `.github/ci-suite-source.py`. A run in flight may add one install line to the `suite` job: keep this change out of that job's lines.
