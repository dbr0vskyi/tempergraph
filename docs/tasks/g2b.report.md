# Code report: g2b

## Verification

The four phases built and marked their rows in earlier visits; this visit joined them (status `completed`, no row left to build). What each phase's own plain test runs showed:

- Phase 1: `tests/test_long_command_rule.py` passed (`-n 0`); `test_command_turn_checks.py` and `test_long_commands_declaration.py` passed in an earlier attempt and were not re-run.
- Phase 2: `tests/test_finished_command_rows.py` passed, 10 tests (it failed first because no row was written).
- Phase 3: `tests/test_command_turn_declared.py`, `test_command_turn_runs.py`, `test_command_turn_overlap.py` and `test_command_turn_scripts.py` passed, 35 tests; `ruff check src tests` and `mypy` were clean.
- Phase 4: `tests/test_command_turn_text.py` passed, 7 tests.

The plan's three verification commands (the long `python -m pytest` list of 19 test files, `ruff check src tests`, `mypy`) are run once through `tempergraph self-check`, after the plan is marked completed and this report written. The gate runs them itself; their result is its evidence, not this report's.

Specs read for step 7, outside the plan's front matter: a search of `plugins/tempergraph/docs/` specs and guides for the long-command rule (`no recorded run`, `command_turn_wait_s`, `machine_busy`, `takes the turn`) found text only in the four specs and the guide the plan already names. No other behaviour is made false.

Time of 20 calls of an undeclared quick command in one check (plan U5): no figure was measured in this session. The test of row 3.4(c) (`test_trn_ac13_twenty_quick_calls_of_a_check_cause_no_wait_and_no_pause`) runs the 20 calls beside a holder and asserts 20 rows, no wait and no pause; a call without reuse writes its row with an empty key, so no tree is hashed for it.

## Deviations

- Row 3.1 to 3.3 (phase 3): `_commit_naps` takes `declared` with default True as the plan says, but the two short-command tests of `test_command_turn_runs.py` (recorded-short and short-share) and the lone-run test of `test_command_turn_overlap.py` pass `declared=False`: a declared command is long whatever its row says.
- `test_command_turn_runs.py`: the holder timer of two tests went from 1 s to 4 s, because the run's start-up could outlast 1 s and the check then missed the held turn.
- Row 3.6: the test is at context level (a real `RunLock` holder and a preview `CheckContext`), not two full runs.
- Row 3.4(c): the 20-call check uses the existing fixture `scenario_check` (a NAPPLAN plan file), so no new fixture file.
- Row 3.3: `_run` gets `declared`, defaulting to "no row seeded".
- Phase 1 (row 1.2): the comment of `test_ltg_ac8_the_preview_reads_is_long_and_the_turn_reads_is_short` also carries TRN-AC14.
- The row-count files `test_command_killed.py`, `test_check_at_base.py` and `test_commands_left_to_the_gate.py` were not run by phase 2; they run in the plan's verification command.
- Row 4.3 (plan said the rewording is shorter than the line it replaces; it was not): the first wording of the CHK-B13 scenario put `check-contract-and-command-runs.spec.md` over its 30 KB budget (30,745 bytes; `test_spec_budget.py` failed). The scenario now reads "THEN it is never returned as reused and runs again", shorter than the original; `test_command_turn_text.py` and `test_spec_budget.py` pass. The plan's row text for 4.3 is therefore not the wording in the file.
- `plugins/tempergraph/engine/tests/test_check_at_base.py` (no row names it; the plan held that the row-count files break no count, which was wrong): `test_an_environmental_fail_at_a_gate_escalates_with_no_judge_and_no_retry` counted one row, the run at the base. Under KIL-B22 the gate's own run leaves a row too, so the assertion now expects `(False, 128, False)` then `(True, 128, True)`. It still asserts the run at the base was recorded; no assertion was weakened or skipped. I found this by running `test_check_at_base.py`, `test_command_killed.py`, `test_commands_left_to_the_gate.py`, `test_spec_budget.py` and `test_source_rules.py` after the preview showed the verification command failing at the gate (exit 1) and at the base (exit 5).
- `plugins/tempergraph/engine/tests/test_command_turn_gate.py` (no row names it; the plan held it passes as it is, which was wrong): `_busy` committed the declaration for every command, so `k`, seeded as a short row, was long by declaration and waited, and `test_trn_ac6_a_killed_command_wins_over_a_spent_wait` got `machine_busy` and not `command_killed`. `_busy` now commits the declaration only when it seeds no row (`declared=not seed`). No assertion changed.
- No row left unmarked.
