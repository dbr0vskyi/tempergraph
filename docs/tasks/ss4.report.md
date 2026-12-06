# Code report: ss4

## Verification

Each phase ran only the test files its rows name, as plain commands. The plan's verification commands were run once, through the engine's check preview, after the plan was marked completed and this report written (the preview's result is the gate's evidence, not repeated here).

- `cd plugins/tempergraph/engine && python -m pytest tests/test_published_rows.py tests/test_run_aggregate.py tests/test_aggregate_verb.py tests/test_contract_tables.py tests/test_operator_surface.py tests/test_cli_help.py tests/test_engine_workflow_boundary.py tests/test_version_places.py tests/test_repository_versions.py tests/test_reports.py`: phase runs saw `tests/test_published_rows.py` 25 passed (phase 1), `tests/test_run_aggregate.py` 26 passed (phase 2), `tests/test_aggregate_verb.py` 24 passed (phase 3); the table-pinning test files were not run in a phase and are left to the preview.
- `cd plugins/tempergraph/engine && ruff check src tests`: ruff was clean on the files of phases 2 and 3; the full command is left to the preview.
- `cd plugins/tempergraph/engine && mypy`: not run in a phase; left to the preview.
- `python -m pytest site/tests/test_run_stats_data.py site/tests/test_stats_page_site.py site/tests/test_stats_page_text.py`: phase 4 ran `site/tests/test_run_stats_data.py` alone, 1 passed; the two other files were not run in a phase.
- `ruff check site/tests/test_run_stats_data.py`: not run in a phase; left to the preview.

What the preview showed: the first command (the ten engine test files) exited 1 at the gate and 5 at the base commit, so the preview judged it environmental; the other four commands ran. Running the seven test files that no phase had run (`test_contract_tables`, `test_operator_surface`, `test_cli_help`, `test_engine_workflow_boundary`, `test_version_places`, `test_repository_versions`, `test_reports`) showed exactly three failures, all `tests/test_version_places.py::test_a_package_is_stamped_on_the_new_engine` for `temperspec-tgraph`, `release-notes-tgraph` and `doc-refresh-tgraph` (`stamp.json` says engine 0.11.0, `ENGINE_VERSION` is 0.12.0). The change of this run causes them: the version bump of rows 4.7 to 4.10 makes the three stamps old. The stamps are outputs of the regenerations that `tempergraph.regenerations.json` declares (`tempergraph author verify plugins/<name>`, run after the code step on the engine source), so they were not edited by hand; the regeneration is to write them again. Until it does, that command fails on these three tests, and the failure belongs to this change, not to the base.

Limits the plan states, kept:

- AC 4, regeneration: the rows of the stats branch behind `site/data/run-stats.json` are not in the repository, so the verb did not rebuild that file in this run. The file keeps its bytes. What proves that the verb gives the script's bytes is the equality test of `tests/test_run_aggregate.py` (RSA-AC16) over the rows fixture, against `tests/fixtures/published_rows_expected.json`, which was captured from the script. The operator's regeneration through the verb and the byte comparison after landing stay the owner's step named in the task.
- AC 3, "reported by its key and field": the verb keeps PRR-B10 and reports a refused row by `line <n>` and the field, never by machine or thread name, because RSA-B15 and PRR-B10 keep those names out of every output. Exit code 2.
- Version 0.12.0 and the change-note id `E0.12.0-1` are working numbers that the merge may renumber.

Specs read beyond the plan's list (step 7): a search of the spec folders for the verb's commands, fields and messages (`aggregate`, `run_stats`, `--commit`, `--out`) found no behaviour the change makes false, and no spec was edited in this step.

## Deviations

- Phase 1: row 1.1 (the fixture module) was already committed by an earlier visit and matches the row; no file changed in that visit, row marked.
- Phase 2: the equality test (2.3 a) and the two-workflow test (2.3 b) were written after `run_aggregate.py` existed, so they passed on their first run and were not seen red. The plan's verification commands were not run in the phase.
- Phase 3: `main.py` carries the `aggregate_cli` import merged into the existing `observe_cli, schedule_cli` import line (ruff isort), the `COMMANDS` entry on the `run` line, and the light check as a tuple (`a.verb in ("help", "aggregate")`). The earlier visit marked rows 3.2 to 3.4; this visit added four tests for PRR-AC5 to `test_aggregate_verb.py` (three refused rows naming `ended_at`, `thread_id` and `reason`; exit 0 with no reason and a null cost read).
- Phase 4: test row 4.1 passed on its first run, since it pins committed data that the swap leaves unchanged, so there was no red step. Removal rows 4.2 and 4.3 are marked and the two files are no longer in the tree. The other site tests and `ruff check` on the site test were not run in the phase. The `stamp.json` files of the plugins still read 0.11.0; the plan names no row for them, and they are written by regeneration, not by hand.
- No row is left unmarked.
