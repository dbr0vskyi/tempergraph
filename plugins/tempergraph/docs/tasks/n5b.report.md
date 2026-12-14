# Code report: n5b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_base_run_environment.py::test_cro_ac8_an_environment_that_reaches_the_workspace_or_main_checkout_is_not_a_base_run` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_check_record_commands.py::test_crr_ac6_crr_ac8_every_refused_call_is_an_entry_with_a_reason_and_no_argument_text` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_command_run_overlay.py::test_cro_ac6_a_git_nul_or_long_path_is_a_refusal_not_an_exception` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_command_run_overlay.py::test_crr_ac4_a_call_with_no_overlay_is_as_it_was` |

Other tests that carry the spec criteria: CRO-AC7 in `test_command_run_overlay.py` (`test_cro_ac7_*`), CRO-AC9 in `test_base_run_environment.py::test_cro_ac9_a_route_the_engine_does_not_read_is_an_ordinary_base_run`, CRR-AC7 in `test_check_record_commands.py::test_crr_ac7_a_command_whose_program_is_missing_did_not_start`, CRR-AC9 in `test_check_record_commands.py` (`test_crr_ac9_*`) and `test_command_run_reuse.py` (line 252).

## Verification

This visit was the join over phases 1 to 4, which had built and marked all rows. I changed no code and ran no test in this visit; the figures below are the phase sessions' own reports of plain runs of the test files their rows name, and the gate runs the plan's commands itself.

- Phase 1: `tests/test_command_run_overlay.py`, 39 passed, the new CRO-AC6 and CRO-AC7 tests failed first for the right reasons.
- Phase 2: `tests/test_base_run_environment.py`, 3 tests passed; ruff clean on the changed files.
- Phase 1 (second visit): `tests/test_command_run_overlay.py`, 42 passed; the link-loop and lone-surrogate test failed first with `UnicodeEncodeError`, then passed after the `run/checks.py` fix.
- Phase 2 (second visit): `tests/test_command_run_overlay.py` and `tests/test_base_run_environment.py` passed; the stored-overlay-result and held-run test of row 2.5 was added.
- Phase 3: `tests/test_check_record_commands.py`, `tests/test_command_run_reuse.py`, `tests/test_command_run_overlay.py`, `tests/test_command_python_path.py` and `tests/test_check_at_base.py` passed with `-n 0`; ruff clean on `src` and the two new test files. A later visit added a test through `CheckContext` and `command_entries` for the causes the record test cannot reach (16 passed in `tests/test_check_record_commands.py`).
- Phase 4: `tests/test_repository_versions.py`, `tests/test_release_content.py` and `tests/test_version_places.py` passed after the entry's `line` was shortened under the 25-word limit.
- The plan's three commands (the pytest list, `ruff check src tests`, `mypy`) are run once through `tempergraph self-check`, as the last step.

## Deviations

- Row 3.9 lists the reason words `overlay refused`, `python path refused` and `environment refused`. The code gives each refusal its own reason string, so `reason` equals `extra["refused"]`, and adds `left to the gate` and `runner missing`. Spec CRR-B10 states this set and outranks the plan row; the plan's wording is at fault, and the owner may confirm the spec's set is the one meant.
- Row 3.3: a killed command pauses `command_killed` (the existing KIL route) and its check record reads FAIL; the test asserts that route. A refused call and a command that did not start give `environmental` and MAYBE.
- Row 3.1/3.3 tests: the refusal test appends to the suite's `PYTHONPATH` so the worker still finds the engine source.
- Row 2.1: the fixture check sets `os.environ["PYTHONPATH"]` in its own process from a case plan, because the workspace path is known only during the run; the suite's conftest `PYTHONPATH` stays as baseline.
- Existing tests that pinned the old behaviour were changed as the plan says: `test_command_run_overlay.py` (`_refused` helper), `test_command_python_path.py` (the `ctx.runs` comparisons) and `test_check_at_base.py` (the number of runs is `before + 1`).
- Row 4.1 names no test file; the change-note tests named in phase 4 above were run instead.
- Spec search of step 7 went no further than the specs the plan names; no spec found false by the change.
- Every row was already marked by the phases; this visit set the plan's `status` to `completed` and wrote this report.
