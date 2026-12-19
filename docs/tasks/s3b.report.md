# Code report: s3b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_base.py::test_oso_ac1_a_later_declaration_leaves_the_base_source` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_probe.py::test_oso_ac6_a_base_source_starts_while_its_program_is_unchanged_and_not_after_an_edit` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_probe.py::test_oso_ac6_a_step_committed_declaration_and_forging_script_start_no_source` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_base.py::test_oso_ac1_a_base_with_no_usable_declaration_starts_no_source` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_base.py::test_oso_ac2_a_run_with_no_base_commit_asks_no_source` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_outside_fallback.py::test_ocr_ac3_a_source_that_never_answers_stays_inside_the_checks_limit` |
| AC 7 | done | The criterion is about what the specs say and their budget, so no test through a public entry point exists; the engine's spec budget and spec form tests read the two specs, and a document test in the neutral file checks the guide and the change note. |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: not run by me as a plain command (the session rules allow only the phases' own test files); the phases' own runs showed: phase 1 `test_outside_folders.py` 13 passed; phase 2 `test_outside_origin.py` and `test_outside_declaration.py` 39 passed; phase 3 `test_outside_calls.py` passed; phase 4 `test_outside_neutral.py` 2 passed. The one run of the plan's commands is the preview of the end of this session; the result is the gate's evidence.
- `cd plugins/tempergraph/engine && ruff check src tests`: see the preview.
- `cd plugins/tempergraph/engine && mypy`: see the preview.

Fixtures changed to commit the declaration at the base ("the fixture now commits the declaration at the base"): the shared `Repo.ctx` of `test_outside_calls.py` (used by `test_outside_fallback.py`, `test_outside_guards.py`, `test_outside_neutral.py`, `test_outside_off.py`), `_context` and `_declare` of `test_outside_fields.py`, and `test_outside_canary.py`, which now runs the whole workflow in a worktree (`run.workspace` `worktree`) so the run has a base commit; its assertions about what is published are unchanged. `test_outside_fallback.py` (the folder outside git and the repository with no commit) now expects `no base commit` where it expected `not asked`. `test_outside_declaration.py` takes the entry with an absolute first word out of the list of entries that declare no source and adds the test of what is still refused.

Follow-up request: the package-side readers of the same declaration file in the workflow package stay as they are (out of scope of the task).

Step 7, specs read outside the plan's front matter and found not made false: `check-contract-and-command-runs.spec.md` (CHK-B11, CHK-B18 to CHK-B21: the run at the base and the outside-sources pointer), `command-run-reuse.spec.md` (the `reason` words of a `not_started` or `killed` entry; the outside words are `outside_result` words of a command that ran, not reasons), `script-units-and-hybrid-steps.spec.md` (`git.base` given to a script), `command-run-overlay.spec.md`, `command-limit-from-recorded-durations.spec.md`, `judge-read-share.spec.md`, `loop-failure-facts.spec.md`, `artifact-review-view.spec.md` and the specs README (its OSO line is present).

## Deviations

- None from the plan. Rows 1.1 to 4.3 were built and marked by earlier visits of this step; this visit built no row, set the plan's status to `completed` and wrote this report.
- No Completed cell is empty.
- I ran no ruff or mypy as plain commands; they run through the preview.
