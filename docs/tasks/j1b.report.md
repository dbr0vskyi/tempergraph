# Code report: j1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_proposals_count_nowhere` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_sheet_orders_judged_first_and_digest_follows_entries` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_one_confirmation_makes_both_cases_reviewed` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_a_digest_that_is_not_the_current_sheet_is_refused` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_label_proposals.py::test_score_and_bar_show_the_label_counts` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_calibration.py tests/test_judge_risk_calibration.py tests/test_label_proposals.py tests/test_contract_tables.py tests/test_shell_skills.py`: the phases ran `tests/test_label_proposals.py`, `tests/test_calibration.py` and `tests/test_shell_skills.py` with `-n 0` and saw them pass (phase 3 printed dots and no summary line); `tests/test_judge_risk_calibration.py` and `tests/test_contract_tables.py` were run in earlier visits. The join session runs the whole command once through the check preview.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean after phase 3; run once more through the preview by the join session.
- `cd plugins/tempergraph/engine && mypy`: clean after phase 3; run once more through the preview by the join session.

## Deviations

- Phase 2: each sheet entry also carries an entry `hash` (used by the state-root record of the printed sheet), and the sheet's last key is `line`. The plan named neither.
- Phase 3: `evals confirm` saves one label per entry through `write_label` (one atomic write each), not one write per case. Before each case it re-reads the case's entries and checks them against the sheet. On a change it stops with exit 2 and names the cases written and not written.
- Phase 3: the completed marks of rows 3.1 to 3.11 were written as eleven edits, not one, because `sed` was denied.
- Phase 4: rows 4.1 and 4.2 already held the planned text from an earlier visit; the phase checked them against SHL-B18 and SHL-B19 and changed neither file. The new test of row 4.3 (`test_evals_skill_proposes_only_on_request_and_never_confirms`, SHL-AC7) passed on its first run, so it was not seen failing.
- Phase 4 (docs only): rows 4.1 and 4.2 had no Completed cell, so one was added to carry the mark.
- Phases 1 to 3: rows already had their change from an earlier visit; those visits changed no source or test file and only wrote marks.
- Step 7, specs read outside the plan's front matter: `lifecycle-and-evals.spec.md` (LIF-B24, a harvest candidate is no label) and `eval-suites.spec.md` (EVS-B5, EVS-B15, rates carry the judge's error). The change makes none of them false. The other specs that matched the search are about run statistics, supervision and cost, which this change does not touch, so I did not read them.
- Join session: the five tests named in the Rows table also carry the task's own id (`AC 1` to `AC 5`) in the comment on their `def` line, beside their spec ids, because the gate looks for `AC <n>`. No test body changed.
- Join session, after the finding `ts-code-named`: the AC 1 row named `tests/test_calibration.py::test_evals_bar_and_label_make_no_model_call`, which does not carry the id `AC 1`. The row now names `test_proposals_count_nowhere`, which carries `AC 1` in the comment on its `def` line and starts at `main(["evals", "label" | "bar" | "score", …])`. No test or source file changed in this visit.
- The AC 1 to AC 5 tests named above are the main proof of each criterion. Other tests of the same file and the rewritten closing assertion of `tests/test_calibration.py::test_evals_bar_and_label_make_no_model_call` carry the same criteria.
- Join session, after the finding on the public entry point: `test_a_later_proposal_replaces_an_earlier_one` (LPC-AC2), `test_proposals_count_nowhere` (LPC-AC3) and `test_classification_of_waiting_answered_and_stale` (LPC-AC4) in `tests/test_label_proposals.py` now start at `main(["evals", "label" | "sheet" | "bar" | "score", …])` through the new helper `label_cli`, not at `cal.write_label`, `cal.usable`, `cal.state` or `lp.classify`. The unused `AGENT2` constant is gone. The file's 14 tests pass with `-n 0`; `ruff check src tests` and `mypy` were clean after the edit. `test_proposal_leaves_everything_but_proposals_as_it_was` still calls `cal.write_label` and is not the only proof of LPC-AC1 or LPC-AC2.
- The review note `docs/tasks/j1b.review.md` lists three non-blocking findings (the text sheet shows the proposer's kind only; the judged-first order uses `judged_blockers`; `confirm` is not all-or-nothing across cases). The plan settled the last one (writes one case at a time, stops and names written and unwritten cases).
- Join session, after the `independent_review` finding on the sheet order (LPC-B5, AC 2): `classify` in `improve/label_proposals.py` keyed the judged-first order on `cal.judged_blockers`, so a judged criterion of severity `major` or `minor` sorted with the check-verified ones. It now keys on every criterion the judge grades (not mechanical, not verified by a check, a person or nothing), of any severity. I wrote `test_sheet_lists_a_judged_criterion_of_any_severity_before_a_checked_one` (AC 2, LPC-AC5) first and saw it fail (`c1` before `c2`), then pass; the file's tests pass with `-n 0`. The other finding of that review (`calibration.py`, not blocking) was not part of the reason and is unchanged.
- Join session, after the finding `ts-code-aligned` (LPC-B5): the text sheet of `evals sheet` printed only the proposer's agent name or kind. `cli/improve.py` now prints `(proposed by <kind>, host <host>, app <app>)` for each entry (`unknown` or `none` when a field is empty). I wrote `test_text_sheet_shows_the_proposers_kind_host_and_app` (LPC-AC5, LPC-B5) first and saw it fail on the old line, then pass. `cli/improve.py` and `tests/test_label_proposals.py` are files rows of the plan already name; no plan row changed. `tests/test_label_proposals.py` and `tests/test_calibration.py` pass with `-n 0`. I did not change `classify`, which tests stale before answered; the finding calls it a minor edge that no scenario exercises.
