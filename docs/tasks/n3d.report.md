# Code report: n3d

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac16_both_arms_are_scored_on_arm_a_labels_and_a_case_on_fewer_labels_is_listed` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_unscorable_counts.py::test_pci_ac18_the_texts_state_the_counts_and_reason_words_and_no_case` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_proposer_evals_restore.py::test_pci_ac15_a_link_evals_comes_back_as_that_link` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac17_every_case_arm_b_does_not_score_is_listed_once_with_a_reason_of_the_set` |

Further tests that carry criteria of the plan: `test_unscorable_counts.py::test_pci_ac19_the_loop_report_gives_listed_cases_of_shown_better_trials` (PCI-AC19), `test_unscorable_counts.py::test_pci_ac11_the_cli_shows_the_listing_of_a_two_label_case` (PCI-AC11, passed from the start as the plan expected), `test_proposer_evals_restore.py::test_pci_ac20_a_copy_an_earlier_session_left_is_named_and_not_touched`, `...::test_pci_ac20_a_put_back_that_raises_keeps_the_copy_and_its_marker` and `...::test_pci_ac20_improve_propose_names_each_copy_and_what_can_be_done` (PCI-AC20), and `test_proposer_evals_restore.py::test_pci_ac15_a_failed_session_leaves_the_link_and_an_absent_evals_stays_absent` (PCI-AC15).

## Verification

- Phase 1 (`tests/test_grader_trial_case_set.py`): all 8 tests passed in the phase's run; the two new tests (PCI-AC16, PCI-AC17) failed on the old code with `KeyError: 'unscorable'` before the `trials.py` change.
- Phase 2 (`tests/test_unscorable_counts.py`, `tests/test_loop_report_rates.py`): passed. The PCI-AC18 and PCI-AC19 tests failed first (no `Unscorable` line, no funnel key); the PCI-AC11 CLI test passed from the start, as the plan expected.
- Phase 3 (`tests/test_proposer_evals_restore.py`, `tests/test_proposal_case_isolation.py`): passed; the new link and leftover tests failed on the base before the code rows.
- The plan's three verification commands (the long `python -m pytest ...` list, `ruff check src tests`, `mypy`) were run once through the engine's preview after the plan was marked completed and this report written; the gate runs them again itself.

Specs read for step 7 (outside the plan's front matter), by searching the spec folder for `unscorable`, `leftover_evals`, `.evals`, `shown_better`, `Pairs:` and the funnel:

- `improvement-data.spec.md` (IMD-B22): the funnel list gains `shown_better_unscorable` beside `shown_better`; the listed funnel stays true, so it is not false.
- `improvement-proposals.spec.md` (PRP-B4, PRP-B8, PRP-B13, PRP-B19, PRP-B23): the draft body gains one count line (PRP-B8 lists "pairs as counts, ..." and stays true), the proposal record gains a `leftover_evals` key only when a copy is found (PRP-B13 states the record's fields and does not forbid more), PRP-B19 is untouched (a listed case is still not counted), and the withheld copy already stood beside the worktree before this change (PRP-B4's "never writing outside the package" is about the proposer's patch).
- `workflow-lessons.spec.md` (line 84): names `shown_better` as a decision only; not affected.

No behaviour of these specs is made false by the change, so the plan is not at fault.

## Deviations

- Row 1.1: the "reword both" case uses a custom outcome edit that rewords both criteria, because the existing `outcome_edit(reword, rename)` renames one criterion, which lists `invalid`.
- Row 2.2: the PCI-AC19 fixture uses three `shown_better` trials (listing 2, 1 and none) and a `not_shown` one listing 4, so `shown_better` is 3 and `shown_better_unscorable` is 3, instead of the plan's 2 and 3.
- Test comments of `test_proposer_evals_restore.py`: the previous attempt was refused because the test named for AC 3 carried `PCI-AC15` but not the literal `AC 3` that the tests of AC 1, 2 and 4 carry. The comments of `test_pci_ac15_a_link_evals_comes_back_as_that_link` and `test_pci_ac20_a_copy_an_earlier_session_left_is_named_and_not_touched` now start `AC 3, PCI-AC..`; no assertion changed, and the file's 10 tests pass.
- No row is left unmarked; every row carries its mark of 2026-12-14.
