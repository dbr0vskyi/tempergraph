# Code report: n3b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_analysis_case_isolation.py::test_improve_analyse_verb_gives_its_session_no_case_ac1` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_propose_caller_kind.py::test_a_patch_of_a_caller_that_is_no_person_meets_the_proposers_rules` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_cause_analysis.py::test_session_is_read_only_can_ac3` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_analysis_case_isolation.py tests/test_propose_caller_kind.py … tests/test_improvement_aims.py` (the plan's full list): not run by hand; it is run once through the preview (below). The phases ran only their own files: phase 1 `tests/test_analysis_case_isolation.py` and `tests/test_cause_analysis.py` (29 passed); phase 2 `tests/test_propose_caller_kind.py` (8 passed, and it failed first on the base code with a host-marker call drafted under author `person`); phase 3 `tests/test_release_content.py` and `tests/test_improving_guide_reports.py` (passed).
- `python -m pytest plugins/temperspec-tgraph/tests/test_package_neutrality.py`, `cd plugins/tempergraph/engine && ruff check src tests`, `cd plugins/tempergraph/engine && mypy`: run once through the preview after the plan was marked completed and this report written.

Specs read for step 7 beyond the plan's front matter: `proposal-literal-check.spec.md` (PLC-B8, PLC-B9 drive `improve propose` with a person's patch; no falsified behaviour found; its test file `tests/test_proposal_literal_check.py` is in the verification list), `cause-rates-by-version.spec.md` (CRV-B13, reads `improve analyse`'s refusal message; unchanged). No behaviour of a spec outside the plan is made false.

## Deviations

- Row 1.2: the one existing assertion that changed is `test_cause_analysis.py::test_session_is_read_only_can_ac3`, line 370. It was `assert req.workdir == pkg`. It now asserts that the session's folder is not the live package and lies under the session folder. Reason: the session's folder is now a copy of the package without `evals/`, as R1 requires. Line 371 checks that the copy holds no `evals/` and no longer exists after the session. Every other assertion is as before.
- Row 1.1: the new test file builds its package by hand with a name of its own instead of `minimal_package()`. The unmakeable-folder test patches `shutil.copyfile` to make the copy fail (no other way to make a folder that cannot be made); it replaces a standard-library function, not one of the engine.
- Row 3.1 and 3.2: the plan's marks of phase 3 went in two edits instead of one (the Completed cells only).
- Phase 3 rows name no test file; `tests/test_release_content.py` and `tests/test_improving_guide_reports.py` were run as the nearest checks.
- MUST-FAIL proof on the base commit: not done as a run of the new test files against a detached worktree of the base commit, because this step may run only read-only git and the declared test commands. Only phase 2 saw a test fail on the base code (`tests/test_propose_caller_kind.py`: a host-marker patch was drafted under author `person`). The phase 1 test file was not run against the base source; on the base the session's folder is the live package, which holds `evals/`, so its stand-in session lists those files.
- The phase 2 notes say `tests/test_proposal_case_isolation.py` and `tests/test_proposal_literal_check.py` were not run by that phase. They drive `improve propose --patch` through the cli helper, which may classify as a non-person. They are in the plan's verification list, and the preview runs them.
- The first preview found `ruff check` failing (F401, an unused import `load` in `tests/test_propose_caller_kind.py`, row 2.1's file). I removed the import and re-ran that test file (8 passed).
- Return from the code gate (`ts-code-named`): no test carried the ids `AC 1` and `AC 2`, only `PCI-AC5` to `PCI-AC9`. The tests of rows 1.1 and 2.1 now carry `AC 1` and `AC 2` in a comment, and row 1.1's file holds one more test, `test_improve_analyse_verb_gives_its_session_no_case_ac1`, which runs the `improve analyse` verb through the CLI helper (the earlier tests call `analysis.analyse` directly). Its stand-in session does not echo the files it opened into its reply, because the echoed text of a whole package trips the `literal` refusal on the verb's record; the echoing stand-in stays in the other tests. Both test files pass (13 tests). No source file changed in this visit.
- Row 1.4 (link test) was added to `tests/test_analysis_case_isolation.py` in the last visit of phase 1; a link to a case file and a link outside the package are not copied. Its phase run (`tests/test_analysis_case_isolation.py`, `tests/test_cause_analysis.py`, `-n 0`) showed a progress line ending `[100%]` and no failure line; no pass count was printed. This test was not run on the base source.
- Row 2.3, review defect: the `--patch` help in `cli/improve.py` was re-wrapped so every line is within 110 characters with aligned continuation; no behaviour changed. Phase 2 run in that visit: `tests/test_propose_caller_kind.py` and `tests/test_cli.py`, 33 passed; `ruff check` on `cli/improve.py` passes. That visit did not run the base-commit must-fail check and did not search specs outside the plan for help-text claims.
- Phase 3 (rows 3.1, 3.2): marked in an earlier visit; this visit changed nothing there. `tests/test_release_content.py` and `tests/test_improving_guide_reports.py` passed (42 tests).
- `tests/test_cause_analysis.py`, line 360: the comment `# AC 3` was added to the `def` line of the existing test so it carries the task criterion's id; no assertion changed.
- No other deviation. No file outside the plan's rows changed.
