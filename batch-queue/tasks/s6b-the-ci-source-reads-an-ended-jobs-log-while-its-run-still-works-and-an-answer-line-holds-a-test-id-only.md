# The CI source reads the log of a job that has ended while its run still works, and a line of its answer holds a test id and nothing else

Ready (2027-01-02), stream B (repository tooling; continues `s6`, #698), small, one run, target 15 USD. REPOSITORY only: `.github/ci-suite-source.py`, its tests under `plugins/tempergraph/engine/tests/test_ci_suite_source_*.py`, the specs `ci-suite-results.spec.md` and `ci-suite-answer-text.spec.md`, and the guide's section on the CI source. No engine or package source changes.

Start note (operator, written by an agent; no decision of the owner is quoted). This run starts from the landing branch of `s6`, which the landing review did not land, for two findings.

First, the real check of `s6`'s criterion 6 failed on the code host. The check was a side commit with one deliberately failing engine test, asked for the engine's whole suite through the program. The program answered `exit_code` 1, and both failed jobs' lines ended `(log unreadable)`, so no test was named. Cause, checked by hand: the program asks for a job's log with the host tool's run view and its log option. That view refuses every log of a run that is still in progress ("is still in progress; logs will be available when it is complete"). The program answers early, once the command's own jobs have ended while other jobs of the run still work, so it asks for logs exactly when they are refused. The host's API for one job's log gave the same job's log at that moment, with the `FAILED <id>` line in it.

Second, the landing review found that a log line shaped like the declared failing-test line puts its whole tail into the answer as a "test id" when no ` - ` follows: a token, a home path or 100,000 characters. This breaks CIS-B20 and criterion 1 of `s6`. The check for `/` and `..` looks only at the file part of an id, not at what follows `::`.

Known to bear on it, read before the plan: `s6`'s request and notes (`docs/tasks/s6.*.md`), the two specs named above (CIS-B5, CIS-B6, CIS-B13, CIS-B20, CIS-B26, CIS-B27, CIS-B28, CSA-B1 to CSA-B4), `tempergraph.commands.json` (`test_file_failures`: `names` and `pattern`), `plugins/temperspec-tgraph/docs/specs/failing-test-comparison.spec.md` (how names are compared with a machine run's), `outside-command-results.spec.md` (OCR-B9 to OCR-B18, the answer's form and scrubbing), the guide `running-workflows.guide.md` (the section on the CI source), and `.claude/rules/temperspec/spec.rule.md` (ids and their reuse).

## Acceptance criteria

1. The log of a failed job of the command is read once that job has ended, whether or not the run it belongs to has ended. A log the host gives is read in its own line format (time stamps and any other prefix of the host removed) before any failing test is looked for in it.
2. A line of the answer that names a failing test holds a test id and nothing else of the log. It is a path inside the command's folder, followed only by test parts and parameters that hold no whitespace, no absolute or home path and no `..` part, and it is no longer than a bound the spec states. The answer holds at most a number of such lines that the spec states. A log line that looks like a failing-test line but whose id does not keep these rules names no test, and its job counts as naming none (`no failing test named` when no test of the job is left). The same test keeps the same name as a machine run of the command gives it.
3. A failing-test line whose message holds a tab keeps its test.
4. Every behaviour id keeps the meaning it was defined with. A behaviour whose rule changed in `s6` so that its id now means something else is retired, and the rule it now states has a new id. Tests and comments name only ids that exist.
5. Tests, without a network, with a stand-in code host: a failed job of a run still in progress whose log is read and names its test; a log in the host's own line format; a failing-test line whose id holds a token-like text, one whose parameter holds a home path, and one over the length bound, none of which enters the answer; a message with a tab. Each new test fails at this run's base. Every existing test stays unchanged, or its change is explained.
6. Checked once for real at the landing review, not by a step: the same side commit with one deliberately failing test, asked through the program while other jobs of the run still work, answers with that test's name.

The proof that each new test fails at the base is made at the landing review. No criterion asks a step to run a test at the base.

Version and notes: repository tooling only, no change note.

Verify: the repository's declared commands for the engine (the CI source's tests live in the engine's test folder), each whole-suite command written exactly as `tempergraph.commands.json` declares it (no added option); the test files the run adds or touches may also be run alone with `-n 0`; `ruff check` on the changed Python files; `python .github/check-versions.py` against the run's base, as CI runs it.

## Out of scope

The declared `names` and `pattern` in `tempergraph.commands.json` (they are shared with the machine's reading), the engine's comparison of failing tests, which runs are cancelled or left to end (settled in `s6`), and the trust rules (the workflow file, the commit, the event).

Must not run beside: a run that edits `.github/ci-suite-source.py`, `ci.yml` or the two CI source specs. It edits no engine source, so it may run beside `op2`, `vo1`, `us1`, `sg3` and `tw1`. This run edits the program the engine would call for its own suites, so the engine leaves those calls `source program changed` and runs its suites on the machine (OSO-B4).

Likely files: `.github/ci-suite-source.py`, `plugins/tempergraph/engine/tests/test_ci_suite_source_reads.py` (its stand-in host), `plugins/tempergraph/docs/specs/ci-suite-answer-text.spec.md`, `ci-suite-results.spec.md`, the guide's section.
