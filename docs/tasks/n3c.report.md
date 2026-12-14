# Code report: n3c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac10_cases_a_patch_left_unscorable_are_listed_and_the_rest_are_paired` (also `test_pci_ac12_a_listed_case_is_counted_nowhere`, and `test_pci_ac11_improve_trial_shows_the_listing_and_json_holds_the_record` through the `improve trial` CLI) |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac13_the_record_holds_the_digest_of_the_cases_before_the_patch` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_proposer_evals_restore.py::test_pci_ac14_a_finished_session_leaves_every_entry_as_it_found_it` (failed session, session-written paths and a link in place of `evals` are the three tests after it) |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_ac_4_a_trial_that_loses_no_case_has_the_record_it_had` (producer trials and the refusal: `test_ac_4_a_producer_trial_is_as_before_and_an_arm_with_no_case_is_refused`; no existing test changed) |

## Verification

- Phase 1: `tests/test_grader_trial_case_set.py` (new, 7 tests) and `tests/test_proposal_case_isolation.py` (unchanged) passed; ruff and mypy clean.
- Phase 2: `tests/test_proposer_evals_restore.py` and `tests/test_proposal_case_isolation.py` passed; ruff check on the two changed files clean.
- Phase 3: `tests/test_release_content.py`, `tests/test_version_places.py`, `tests/test_improving_guide_reports.py` passed.
- Final run of `cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests` and `mypy`: through the preview command (see the end of the session).
- Why each new test fails on the base, by reading the base code: no `unscorable` and no `case_set_digest` key is written (`trials.py`, the grader record), and the restore in `propose` copies `is_file()` entries only (`proposals.py`), so links and empty folders are lost and the proposal is `refused` with `evals_touched`. The base-commit run itself is left to the landing review (triage, out of scope).

Specs read beyond the plan's front matter for the changed sources (`trials.py`, `cli/improve.py`, `proposals.py`): `run-options.spec.md` and `workspace-and-concurrency.spec.md` mention `improve trial` only as a command in a list; no behaviour in them is made false.

Candidate issue for the owner (not fixed, as the plan says): a case with some stale labels may be inconsistent between arm A's share (over all labels) and arm B's (over current labels).

## Deviations

- Row 1.1: the plan says the pair set equals that of a brief-only patch; a listed case cannot be in a pair, so the test asserts the brief-only pair set minus the listed cases.
- Row 2.1: the test's expected snapshot is taken from the worktree right after `worktree add` (umask changes modes there), not from the original package. A test detail only.
- No row left unmarked; no existing test changed; no spec behaviour made false.
