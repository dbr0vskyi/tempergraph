# Code report: g4a

## Verification

The four phases ran in separate sessions and committed their rows; this session is the join. Every row of the plan carries its mark (2026-12-05) and the plan's status is `completed`. The full verification commands were run once, through the engine's check preview, after this report was written.

- `cd plugins/tempergraph/engine && python -m pytest tests/test_check_time_limit.py tests/test_killed_command_facts.py tests/test_command_killed.py tests/test_detail_pause_block.py tests/test_settings.py tests/test_validate.py`: phase runs passed. Phase 1 ran `test_check_time_limit.py` and `test_validate.py`. Phase 2 ran `test_check_time_limit.py` (29 passed, on one process and on the default workers). Phase 3 ran `test_killed_command_facts.py`, `test_validate.py`, `test_command_killed.py`, `test_detail_pause_block.py`, `test_command_turn_checks.py`, `test_commands_left_to_the_gate.py` and `test_command_turn_worker.py`, all on one process.
- `cd plugins/tempergraph/engine && python -m pytest`: not run by any phase, by plan; left to the preview.
- `cd plugins/tempergraph/engine && ruff check src tests`: phases 1 and 2 ran ruff on the files they changed and it was clean. Phase 3 fixed a SIM300 finding in `test_killed_command_facts.py` and did not run ruff again afterwards.
- `cd plugins/tempergraph/engine && mypy`: phase 1 ran it clean; phase 3 did not run it.
- Phase 4 changed documents only (the guide, `pauses.md`, `contracts.spec.md`); no test file ran. `contracts.spec.md` was 18,482 bytes at HEAD, under the 30,720 cap.

Specs read beyond the plan's front matter: a search of `plugins/` documents for `last_finished_s`, `check_timeout_s` and `command_summary_patterns` found only `contracts.spec.md`, `check-time-limit.spec.md` and `killed-commands.spec.md` among specs (all in the plan), plus task notes, a plan and an ADR (records, not edited). No other spec was made false.

## Deviations

- Phase 1: the tests set the key through a settings file's `overrides`, because a file's `defaults` cannot name a unit (existing rule `unit_in_defaults`). `run --check` is compared to `config show` by `settings_digest` only, because `run --check` prints no rows.
- Phase 2: a command killed inside the gate gets a `limit_s` a few milliseconds under the gate's limit (the deadline starts at the check's start), so those tests compare with a 1 s tolerance rather than equality. The `retry` run-alone rows are exact. The tests reuse `scenario_check` with a large per-call limit and add no fixture file.
- Phase 3: the run-alone test in row 3.2 sets `summary_patterns` directly on a context. The gate, worker and preview tests use only the workflow declaration. The preview test reads the killed rows of `command_runs.jsonl`. Ruff and tests were not re-run after the last ruff fix (SIM300), and mypy was not run in that phase.
- Join visit (after a review finding on CLIM-AC3): `tests/test_check_time_limit.py` gained two CLIM-AC3 tests that run the outcome gate with a check command of 4 s. With `outcome.json` holding 2 the gate pauses with reason `command_killed` and `limit_s` of at most 2; with `--set outcome.check_timeout_s=60` the same run finishes, the check passes and the nap log shows the command ran to its end. They ran on one process (31 passed in the file) and `ruff check src tests` was clean. The test file already belonged to row 2.x, so no row changed and no other file changed.
- No row is left unmarked.
