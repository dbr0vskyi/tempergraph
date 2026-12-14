# Code report: n6b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_proving_base_verdict.py::test_ptb_ac10_a_base_run_that_ran_no_test_is_not_verified_whatever_its_exit_code` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_proving_base_count.py::test_ptb_ac14_one_line_counts_the_verdicts_and_names_each_file_not_verified` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_proving_base_skip.py::test_ptb_ac15_a_failed_verification_command_starts_no_base_run_of_a_proving_file` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_proving_base_unfinished.py::test_ptb_ac6_a_plan_whose_only_file_is_not_verified_has_no_failing_finding` |

## Verification

- `cd plugins/temperspec-tgraph && python -m pytest tests`: left to the gate. Each phase ran only the test files its rows name, and all passed:
  - Phase 1: `test_proving_base_files.py` (4 passed, `-n 0` this visit) and, in an earlier visit, the six other files of the phase (39 passed in all).
  - Phase 2: `test_code_base.py` (12 passed, `-n 0`) and, in an earlier visit, `test_proving_base_command`, `_count`, `_skip`, `_files` and `_reuse` (26 passed) and `test_proving_base_unfinished` (4 passed).
  - Phase 3: `test_judge_reading.py`, `test_base_proof_line.py` and `test_package_neutrality.py` (116 passed).
- `cd plugins/temperspec-tgraph && ruff check .`: see the preview run at the end of the visit (not run on its own).
- `mypy` was not run.

Existing tests changed because they pin what changes (plan section 0, last bullet):

- `tests/test_proving_base_reuse.py`: it read the end of the evidence line (`run`, `reused`), and the line now holds more than its start.
- `tests/test_proving_base_verdicts.py`: a new file that imports a module the change adds ends at an import error, which is now `not verified`.
- `tests/test_proving_base_unfinished.py`: a non-zero base run counts as a failure only when a test failed, so the fixture run carries a tail that shows `1 failed`. Its "not verified" assertion is narrowed to the file's own line, because the new `Base proof:` line holds "0 not verified".
- `tests/test_proving_base_files.py`: the `scripted` helper takes an optional `tail`.
- `tests/test_code_base.py`: a failing verification command now starts no base run of the proving file.

Specs read for step 7 (not named by the plan, none made false):

- `overview.spec.md`: it says the gate "reports as not verified a file whose base run cannot tell", which the change keeps.
- `verification-commands.spec.md` (VCG-B5): starts are counted as before, and a skipped base run adds none.
- `outcome-gate.spec.md` (OGT-B16, OGT-B17): the change touches only the code check's base runs, not the outcome check's command comparison.
- `check-commit-reads.spec.md` and `independent-review.spec.md`: no behaviour about base runs of proving files.

## Deviations

- None from the plan. All rows 1.1 to 3.6 are marked `✓ 2026-12-14`.
- Choices where the plan was loose:
  - An import error is checked before the ran-no-test check only for a non-zero exit.
  - A not-verified line reads `not verified: <reason>`.
  - The refusal is a `_Refusal(reason)` NamedTuple.
  - A proof-table command that names the file but whose start matches no declared runner gets the same refusal.
  - With two proof-table rows for one file, the first that names it decides.
  - The `Base proof:` line is the first of the base evidence lines, and `code_check` finds it by prefix to store it.
  - `_shown_command` reads `traceability._commands_doc` and `_texts`, which are private to that module.
- This visit added `AC 4` to the comment of one test in `tests/test_proving_base_unfinished.py` (comment only), because the proof table points AC 4 at that file and no test there carried the id.
- The change note `E0.9.0-21` is 24 words. An earlier note said 25, which was a miscount.
