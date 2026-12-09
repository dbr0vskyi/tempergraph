# Code report: x-q2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_not_decided.py::test_ndc_ac4_a_gate_with_no_judge_asks_a_person` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_not_decided.py::test_ndc_ac3_the_judge_is_given_the_finding_its_reason_and_the_sentence` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_judge_remarks.py::test_rmk_ac4_remarks_reach_the_next_attempt_or_unit_and_no_other` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_judge_block_place.py::test_jbp_ac5_an_owner_unknown_blocker_pauses_with_no_place` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_judge_reread.py::test_x_q2_ac5_the_other_verdicts_stay_paused` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_gate_back.py tests/test_check_repeat.py tests/test_check_at_base.py tests/test_gate_judgement_files.py tests/test_not_decided.py tests/test_judge_remarks.py tests/test_judge_block_place.py`: the phases ran only the files their rows name (`test_not_decided.py` 20 passed after phase 2; `test_judge_remarks.py` 11 passed; `test_judge_block_place.py`, `test_judging.py` and `test_judge_reread.py` passed after phase 4). The full command, `ruff check src tests` and `mypy` were run once through the check preview at the end of the visit; the gate runs them again.

## Deviations

- Phase 2: the failing-first run hit the 120 s limit, so the failure was seen as exit 1 without its reason. `NOT_DECIDED_SENTENCE` is a new constant in `run/judging.py`; the plan names the sentence but not its wording.
- Phase 2: ruff flagged one import order in `tests/test_not_decided.py`; fixed by hand and not re-run on its own.
- Phase 4: the plan's AC 5 test in `test_judge_reread.py` (row 4.6) is split into three tests, because a repeated `go` on one repo would collide.
- Phase 4: the gate judgement files' marks in `run/nodes.py` (about line 2431) do not carry `owner_unknown`; no row names it.
- Phase 5 rows are docs only and have no test.
- Step 7 (specs outside the plan's front matter): the phases did not run the search. At the join I read `run-events.spec.md` (EVT line 86: the `check` and `judgement` event fields) and `check-contract-and-command-runs.spec.md` (CHK-B14, line 117). Neither is made false: they list the existing event fields and do not exclude the new `not_decided`, `remarks` and `owner_unknown` record keys. Both lists are now incomplete, which is a possible gap in the specs. I did not edit them. `commands-left-to-the-gate.spec.md` line 33 (a `maybe` finding gives a preview result `MAYBE`) and `eval-suites.spec.md` line 27 were found by the search; I read the former and the preview is unchanged. I did not read the latter.
- Rows AC 1 to AC 4: the named tests carried only their spec ids (`NDC-AC4`, `NDC-AC3`, `RMK-AC4`, `JBP-AC5`), so the gate found no test that carries `AC 1` to `AC 4`. Each named test now also carries its task criterion in a comment (`# AC 1` to `# AC 4`); no assertion changed. Earlier in the visit, `ruff` flagged an import order in `tests/test_judge_block_place.py`, which was fixed by hand.
- No row was left unmarked.
