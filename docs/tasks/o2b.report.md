# Code report: o2b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_wait_verb.py::test_wait_timeout_names_the_running_threads_and_prints_no_stop_wtv_ac3` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_wait_verb.py::test_wait_timeout_zero_waits_with_no_limit_wtv_ac8` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_cli_help.py::test_wait_help_shows_the_default_timeout_and_the_exit_codes` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_wait_verb.py::test_wait_any_skip_stopped_wtv_ac9` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_wait_verb.py::test_wait_that_times_out_writes_nothing_wtv_ac1` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: run once through the check preview after the report; the phases' own plain runs of the test files their rows name passed (phase 1: six wait test files, test_contract_tables.py; phase 2: test_wait_verb.py and test_cli_help.py, 17 passed).
- `cd plugins/tempergraph/engine && ruff check src tests`: run once through the check preview.
- `cd plugins/tempergraph/engine && mypy`: run once through the check preview.

## Deviations

- Phase 1: added a helper `_recorded_or_state` in `durability/status.py` that both waits share for the recorded-exit filter (it excludes 124); the 124 recorded-exit test creates the run folder itself because the fixture driver leaves no `exit.json` folder.
- Phase 2: in `test_wait_any_skip_stopped_wtv_ac9` the file-hash baseline is retaken inside the poll callback right after the test frees the paused thread's run lock, because that free (the runner's write) changes the sqlite and ledger files; the wait's own writes are still checked as none. `constants.py` needed no change in phase 2.
- Phase 3: `python site/build.py` and `test_release_content.py` were not run by hand in the phase (`site/build.py` is not a declared command; a person runs it before the commit that touches `site/`). The `line` of entry E0.12.0-20 is about 20 words, under the limit of 25; `test_release_content.py` runs with the suite.
- Retry after the gate: `0.12.0.json` gained a `release.upgrade` step naming E0.12.0-20 (a breaking entry needs a step with a text; `test_version_places.py` and `test_release_content.py` failed without it and now pass); the comments of four tests in `test_wait_verb.py` now carry `AC 1`, `AC 2`, `AC 4` and `AC 5`.
- Retry after `independent_review`: the "How a run ends" table of `running-workflows.guide.md` gained a row for 124 (a `wait`'s time limit, `wait` alone), as row 3.1 of the plan did not say but criterion 3 asks. Row 5 of that table, of `skills/run/SKILL.md` and of `site/docs/cli/index.md` now reads "a run's own timeout" and "never a `wait`'s time limit", so it cannot be taken as a wait's timeout. The files are those of rows 3.1, 3.2 and 3.5. The other findings (`--skip-stopped` accepted without `--any`, the hash baseline of the skip-stopped test) are not blocking and stay as the plan settled them. `site/build.py` was not run by hand (not a declared command).
- No spec was edited and none was found false: the specs read beyond the plan's front matter (CLI-B12 in `engine-cli.spec.md`) stay true.
- No row left unmarked.
