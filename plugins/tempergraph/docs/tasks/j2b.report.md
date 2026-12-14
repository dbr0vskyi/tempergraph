# Code report: j2b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_unread_place_run.py::test_juo_ac4_a_partial_blocker_with_no_mark_and_no_read_gets_one_reread_and_never_a_second` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_unread_place_run.py::test_juo_ac8_the_reread_trigger_is_mark_count_or_both` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_unread_place_pause.py::test_juo_ac6_the_pause_holds_the_question_and_the_files_not_opened` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_unread_place_documents.py::test_juo_ac10_why_gives_the_question_and_the_files_not_opened_in_both_forms` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_unread_place_run.py::test_juo_ac5_a_reread_that_still_rests_on_an_unopened_place_pauses_once_with_no_retry` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_judging.py tests/test_judge_reread.py tests/test_judge_block_place.py tests/test_judge_unopened_places.py tests/test_proposal_judge.py tests/test_loop_report_closed_sets.py tests/test_stop_document.py tests/test_why_verb.py tests/test_detail_pause_block.py tests/test_unread_place_run.py tests/test_unread_place_pause.py tests/test_unread_place_documents.py`: the phases ran the test files each of them names, and they passed (phase 1: `test_unread_place_run.py`, `test_judge_reread.py`, `test_judge_block_place.py`, an earlier run also `test_judging.py`, `test_judge_unopened_places.py`, `test_proposal_judge.py`; phase 2: `test_unread_place_pause.py`, `test_loop_report_closed_sets.py`; phase 3: `test_unread_place_documents.py`, `test_stop_document.py`, `test_why_verb.py`, `test_detail_pause_block.py`). The join visit ran this command once through the check preview, after the plan was marked completed.
- `cd plugins/tempergraph/engine && python -m pytest`: not run by the phases; run once through the check preview at the end (or left to the gate).
- `cd plugins/tempergraph/engine && ruff check src tests`: clean in phases 1 and 2; run once through the check preview at the end.
- `cd plugins/tempergraph/engine && mypy`: clean in phase 1; run once through the check preview at the end.

## Kept and redone

- Kept from the j2 draft, unchanged by any row: `run/unopened.py`, `run/judging.py`, `tests/test_judge_unopened_places.py`, and the two assertions already rewritten in the draft (`test_judging.py::test_jdg_ac17_a_partial_unread_blocker_alone_is_retried`, `test_judge_block_place.py::test_jbp_ac4_an_unread_blocker_keeps_its_verdict_of_jdg_b13`). The phases' runs showed no defect in them.
- Redone or new: every caller and reader of the pure part: `run/nodes.py` (count, re-read trigger, `cited`, `reread_trigger`, `not_opened`), `run/gate.py` (`question` and `not_opened` in `pause_payload`), `improve/report_sets.py` (reason `unread_place`, closed list of `reread_trigger`), `observe/stop_document.py`, `observe/detail.py`, three new test files, the guide's pause table, the two skill references and the `0.12.0.json` entry `E0.12.0-18`.

## Existing test files touched

- `tests/test_judge_reread.py`: `test_jdg_ac13_...` and `test_jdg_ac11_...` rewritten (one renamed for JUO-AC5); they pinned the step retry for a blocker resting on an unopened place, which JUO-B5 replaces with a pause.
- `tests/test_judge_block_place.py`: `test_jbp_ac5_an_unread_blocker_alone_is_reread_once_and_retried` rewritten for the same reason.
- `tests/test_judging.py`: the draft's rewrite of `test_jdg_ac17_...` (kept).
- No other existing assertion changed.

## Specs read in step 7 beyond the plan's list

- `repeat-classes.spec.md` (RPC-B5, RPC-B6, lines 37 and 59): a block "followed by a retry"; a pause with `unread_place` has no retry, so no word changes. Not made false.
- `proposal-judge.spec.md` (PJG-B5, PJG-B7): the proposal judge calls `derive` with no count and keeps the base result. Not made false.
- `gate-judgement-files.spec.md` (GJF-B1): the kept judgement files hold status, evidence, place, fix and marks; the file names of `not_opened` reach no file. Not made false.
- `repeat-classes.spec.md`, `budgets-and-failures.spec.md` (BUD-B11) were searched for the reason and keys (`unread_place`, `not_opened`, `reread_trigger`); no behaviour states a list this change makes false.
- Unconfirmed, no row edits it: `run-events.spec.md` line 86 lists the fields of the `judgement` record without `cited` and `reread_trigger`; it stays true as written and is incomplete.

## Deviations

- Phase 1 and the join: none from the plan. The recorded calls come from `read_session(session_dir(key))` of the grading session, and `can_read` from `tool_access.capability_of` over the judge's view tools.
- Row 2.1: the approval case calls `pause_payload` directly with kind `approval`, because no cheap stand-in reaches an approval pause. The canary check on records covers the `pause` and `judgement` records and the loop report only, since the canary also appears in `agent_run` records.
- Row 3.2: the approval case is checked with the existing payload and interrupt helpers on the `pause` block, not with a real approval run; a real `no_place` run is also covered.
- Phase 4 note: the earlier phase note about the position of the `unread_place` row in the guide was a mistake; the row sits after the `no_place` row, as the plan says. The phase had edited only the cell structure of rows 4.1 to 4.4 of the plan.
- Join visit after a gate finding (`ts-code-named`): the three new test files carried the criterion ids only in their module docstrings. Each test of `test_unread_place_run.py`, `test_unread_place_pause.py` and `test_unread_place_documents.py` now has a comment line in its body with its spec id and the task's `AC <n>` (for example `# JUO-AC4; task AC 1`). No assertion changed. Rows 1.4 to 1.7, 2.1, 2.2, 3.1 and 3.2 name these files already, so no other file changed.
- An earlier visit fixed the import order of `tests/test_unread_place_documents.py` after the first preview failed `ruff check`; it is not a deviation from a row.
- Join visit after the independent review (blocking finding 1): `run/nodes.py` built the per-blocker `not_opened` list only when the judge session had a count, so a pause with `unread_place` from the judge's own `unread` mark alone (no recorded calls, so no count) held `not_opened: []`. The list is now built for every judgement that ends in `unread_place`; with no count no file counts as opened, so each entry holds the files its blocker cites (JUO-B7) and an empty list for a blocker that cites none. `cited` is still written only for a session with a count (JUO-B8). New test `test_unread_place_pause.py::test_juo_ac6_a_mark_alone_from_sessions_with_no_count_still_lists_each_blocker_and_its_cited_files` (JUO-AC6, task AC 3) failed first with `not_opened` empty, then passed. This edit is to `run/nodes.py` and `tests/test_unread_place_pause.py`, files rows 1.x and 2.1 already name. Finding 2 was not blocking and is not addressed.
- No row left unmarked.
