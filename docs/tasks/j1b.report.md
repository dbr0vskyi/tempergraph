# Code report: j1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_proposal_leaves_everything_but_proposals_as_it_was` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_sheet_orders_judged_first_and_digest_follows_entries` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_one_confirmation_makes_both_cases_reviewed` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_a_digest_that_is_not_the_current_sheet_is_refused` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_score_and_bar_show_the_label_counts` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration.py tests/test_judge_risk_calibration.py tests/test_label_proposals.py tests/test_contract_tables.py`: the phases ran `tests/test_label_proposals.py`, `tests/test_calibration.py`, `tests/test_judge_risk_calibration.py` and `tests/test_contract_tables.py` with `-n 0`, and all passed. The join session runs the whole command once through the check preview.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean after phase 3.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 3.

## Deviations

- Phase 2: each sheet entry also carries an entry `hash` (used by the state-root record of the printed sheet), and the sheet's last key is `line`. The plan named neither.
- Phase 3: `evals confirm` saves one label per entry through `write_label` (one atomic write each), not one write per case. Before each case it re-reads the case's entries and checks them against the sheet. On a change it stops with exit 2 and names the cases written and not written.
- Phase 4 (docs only): the rows 4.1 and 4.2 had no Completed cell, so one was added to carry the mark. No test file was run for it.
- Step 7, specs read outside the plan's front matter: `lifecycle-and-evals.spec.md` (LIF-B24, a harvest candidate is no label) and `eval-suites.spec.md` (EVS-B5, EVS-B15, rates carry the judge's error). The change makes none of them false. The other specs that matched the search are about run statistics, supervision and cost, which this change does not touch, so I did not read them.
- Join session: the five tests named in the Rows table now also carry the task's own id (`AC 1` to `AC 5`) in the comment on their `def` line, beside their spec ids, because the gate looks for `AC <n>`. No test body changed.
- The AC 1 to AC 5 tests named above are the main proof of each criterion. Other tests of the same file and the rewritten closing assertion of `tests/test_calibration.py::test_evals_bar_and_label_make_no_model_call` carry the same criteria.
