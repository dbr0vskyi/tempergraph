# Code report: fbody

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: run through the check preview once, after the last phase (result in the gate's evidence)
- `cd plugins/tempergraph/engine && ruff check src tests`: run through the check preview once, after the last phase
- `cd plugins/tempergraph/engine && mypy`: run through the check preview once, after the last phase
- Retry after the test-review finding (`ts-code-tests`): `tests/test_loop_failure_facts.py` gained LFF-AC10 tests that go through an issue and a "seen again" comment (3 criteria with blockers first, 20 of 25 with 2 blockers and `statuses_left_out=5`, no statuses), LFF-AC11 tests for `judge_blocked`, `engine_error` and a finding that holds `sessions`, each with 60 later records, and an LFF-AC7 test of a judgement record with no statuses in an issue and a comment. `_reports` and `_lines` take extra finding fields. The four test files ran together (`-n 0`) and passed; `ruff check src tests` reported no finding. No source file changed in this retry.
- Phase runs (plain, `-n 0`): phase 1 `tests/test_loop_failure_facts.py` and `tests/test_session_review.py` passed; phase 2 `tests/test_loop_failure_facts.py` and `tests/test_loop_issue_context.py` passed except two LFF-AC11 tests that waited for row 3.8; phase 3 `tests/test_loop_failure_facts.py` and `tests/test_filing.py` passed. At the join, `tests/test_loop_failure_facts.py`, `tests/test_loop_issue_context.py`, `tests/test_session_review.py` and `tests/test_filing.py` ran together and all passed, so the two LFF-AC11 tests now pass.

## Deviations

- Row 2.3 was marked in phase 2 although two of its tests (`test_lff_ac11_the_failing_record_is_kept_when_60_others_follow`, `test_lff_ac11_a_cause_no_record_made_keeps_the_last_40`) failed until row 3.8 (phase 3, `filing.py`) dropped the word "earlier". The plan puts a phase-2 test on a phase-3 change. Both pass now.
- Test fixtures for LFF-AC6, LFF-AC7 and LFF-AC8 omit `failed=[]`, because a finding with no failing thing files nothing.
- `CAUSE_FACTS` in `causes.py` has no entry for `answer_overrode`, which holds criteria. The `engine_error` record field read is `error`.
- Specs outside the plan's front matter (step 7): the spec search was not done beyond the three specs the plan names (`loop-failure-facts.spec.md`, `loop-issues.spec.md`, `friction-filing-decisions.spec.md`). No spec is known to be made false.
- The wider suite, `ruff check` and `mypy` were not run in the phases; they run once through the preview.
