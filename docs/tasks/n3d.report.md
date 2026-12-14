# Code report: n3d

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac16_improve_trial_lists_a_two_label_case_a_patch_left_on_fewer_labels` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_unscorable_counts.py::test_pci_ac18_the_texts_state_the_counts_and_reason_words_and_no_case` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_proposer_evals_restore.py::test_pci_ac15_a_link_evals_comes_back_as_that_link` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_grader_trial_case_set.py::test_pci_ac17_every_case_arm_b_does_not_score_is_listed_once_with_a_reason_of_the_set` |

AC 1 starts at the CLI: `test_pci_ac16_improve_trial_lists_a_two_label_case_a_patch_left_on_fewer_labels` runs `improve trial` and `improve trial --json` over a two-label case for a patch that rewords one criterion, one that renames one and one that rewords both, and for a patch that keeps both. Two more tests of the same file call `trial_grader` with only the model call replaced: `test_pci_ac16_a_label_stale_before_the_patch_and_restored_by_it_leaves_both_figures_over_the_current_labels` (PCI-AC16, second clause: arm A holds one current label, arm B both, and both figures are over arm A's label) and `test_pci_ac17_a_case_with_a_renamed_label_and_a_reworded_one_is_listed_once_as_invalid` (PCI-AC17, the mixed case). `trial_grader` is the entry point of the PCI-AC17 test with the listed reasons because a reason of `candidate` or `fixture_changed` for arm B cannot arise through the CLI: both arms read the cases of the live package (PCI-B4), so no patch changes a case's state or fixture for arm B alone; the PCI-AC17 test therefore replaces `cal.usable` for arm B, and that is the only way to reach those two reasons.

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

Read in full against the code (`trials.py` `unscorable_line` and `result_text`, `proposals.py` `report_body`, `loop_report.py` funnel):

- PRP-B8 (draft body "pairs as counts, metrics, spend, noise floor, classes, the rule sentence"): the body gains one count line, `Unscorable cases: <n> (<why> <n>, ...).`, with reason words and no case id; it is a count of the same kind as the pair counts, so the behaviour stays true.
- PRP-B13 (the proposal record's fields): the record keeps every field it lists; `leftover_evals` is an added key written only when a leftover copy is found, so the behaviour stays true.
- PRP-B19 (decision rule): `decide()` in `trials.py` still takes only the pairs, so a listed case is counted in no decision; unchanged.
- PRP-B25 (result comment "holding the decision and the figures of the trial report of PRP-B8 and no run text"): the comment holds the same count line, which is a figure of that report; it holds no case id, label or fixture text, so the behaviour stays true.
- IMD-B22 (the funnel lists `shown_better` among its steps): the funnel gains `shown_better_unscorable`, the sum of listed cases over `shown_better` trials, beside `shown_better`; every listed step keeps its meaning, so the behaviour stays true.

No behaviour of these specs is made false by the change, so the plan is not at fault.

## Deviations

- Row 1.1: the "reword both" case uses a custom outcome edit that rewords both criteria, because the existing `outcome_edit(reword, rename)` renames one criterion, which lists `invalid`.
- Row 2.2: the PCI-AC19 fixture uses three `shown_better` trials (listing 2, 1 and none) and a `not_shown` one listing 4, so `shown_better` is 3 and `shown_better_unscorable` is 3, instead of the plan's 2 and 3.
- Test comments of `test_proposer_evals_restore.py`: the previous attempt was refused because the test named for AC 3 carried `PCI-AC15` but not the literal `AC 3` that the tests of AC 1, 2 and 4 carry. The comments of `test_pci_ac15_a_link_evals_comes_back_as_that_link` and `test_pci_ac20_a_copy_an_earlier_session_left_is_named_and_not_touched` now start `AC 3, PCI-AC..`; no assertion changed, and the file's 10 tests pass.
- Row 1.1's file `test_grader_trial_case_set.py` holds tests beyond the row's description: the CLI test of PCI-AC16 (it replaced the earlier function-level `trial_grader` test of PCI-AC16, which used the same three patches, so the two were merged into one and the key-shape assertion moved into it), and two tests the review asked for, the restored stale label (PCI-AC16) and the renamed-plus-reworded case (PCI-AC17). The file's 10 tests pass.
- No row is left unmarked; every row carries its mark of 2026-12-14.
