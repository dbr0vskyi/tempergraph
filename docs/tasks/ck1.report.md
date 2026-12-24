# Code report: ck1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_command_commit_tie.py::test_crr_ac10_a_word_that_names_a_commit_starts_the_command_again_when_it_moves` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_command_commit_tie.py::test_crr_ac12_a_declared_prefix_is_tied_to_head_also_after_a_cd` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_command_commit_preview.py::test_crr_ac17_a_preview_says_it_judged_the_commit_before_the_work` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_command_commit_tie.py::test_crr_ac1_a_file_reading_command_is_reused_beside_a_head_command_that_starts_again` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_command_commit_tie.py::test_crr_ac18_a_row_whose_key_holds_no_commit_is_not_returned_for_a_tied_command` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_command_commit_tie.py::test_ocr_ac14_a_stored_answer_is_not_returned_after_the_branch_moved` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_command_commit_preview.py::test_crr_ac16_the_gate_judges_the_committed_work_not_the_previews_commit` |
| AC 8 | done | The criterion is about what the specs state, which no public entry point of the engine reads, so only a search of a document's text could test it. |

## Verification

What the test-file runs showed, after the fixes for the previous review:

- `cd plugins/tempergraph/engine && python -m pytest`: the whole suite was not run by hand. `tests/test_command_commit_tie.py` passed (49 tests) and `tests/test_command_commit_preview.py` passed (9 tests). `tests/test_check_at_base.py` and `tests/test_command_run_overlay.py` passed in the same run as those two.
- `cd plugins/temperspec-tgraph && python -m pytest`: the whole suite was not run by hand. `tests/test_temperspec.py` passed (119 tests).
- `cd site && python -m pytest`: not run by hand.
- `cd plugins/tempergraph/engine && ruff check src tests`, `cd plugins/tempergraph/engine && mypy` and `python .github/check-versions.py --base origin/main --head HEAD`: run through the check preview.

Each command runs once after this report, through the check preview, and the gate runs them itself.

The new tests for a branch that moves between two commands of one check, at the base and as a run alone, were each seen failing before the code change. The proof that the new tests fail at the base commit is the gate's and the landing review's. Rows 1.3, 2.3 and 2.7 are guards.

## Specs outside the plan's front matter

- Read for the files of phase 1: none found false.
- Read for the preview's new line, by search: `commands-left-to-the-gate`, `gate-normalising-step`, `check-time-limit`, `prompt-rendering` and `file-removal` (the matching lines). None found false.
- `git.py` only gains new functions, so what other specs state about its existing ones is unchanged.

## Deviations

- Row 1.9: the tests reuse the fake source and the `Repo` fixture of `tests/test_outside_calls.py` and have no fixtures of their own for them.
- Rows 1.10 and 1.13: at the base, git is asked at the top of the refs checkout, because a clone with no checkout has no command folder.
- Row 3.3: C1 also says "of such a command" for the results of a preview and cites criterion 2 as a source, to match what is built.
- The plan's status was set to `completed` by the session of phase 3, as every row was marked.
- Phase 1 did not run the existing test suite or mypy.
- Rows 1.12 to 1.14: after the lookup, git is asked again in the checkout the command runs in, and the context's shared base checkout is made again when it reads other commits than the repository does (CRR-B16). The plan asks only before the lookup. A run alone at the base takes its commits from the checkout it runs in.
- Rows 1.7 and 1.9: the CRR-AC15 tests also run a word that names no commit, and the OCR-AC8 test also asserts that the source answered and no command ran on the machine.
- Row 2.3: the CHK-AC6 test also covers a command tied to no commit; that a preview writes no state stays with `tests/test_self_check.py`.
- Row 2.7: the test also asserts that the first gate call of each command tied to a commit is not answered by the preview (CRR-AC16).
- The fix visit also ran `tests/test_check_at_base.py` and `tests/test_command_run_overlay.py`, which no row names, to check the change to the base checkout.
- Row 2.1: the join removed an unused `typing.Any` import from `tests/test_command_commit_preview.py`, which failed `ruff check src tests` in the first check preview. After the removal that command and the test file (8 tests) passed.
