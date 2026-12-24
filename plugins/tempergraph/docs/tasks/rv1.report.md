# Code report: rv1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_review_unit_declaration.py::test_srv_ac56_the_header_holds_the_units_declaration` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_review_observations.py::test_srv_ac60_a_judge_that_could_not_reach` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_review_observations.py::test_srv_ac59_a_claim_of_an_unread_change_needs_a_changed_file` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_review_observations.py::test_srv_ac61_show_lists_each_dropped_observation` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_review_recheck.py::test_srv_ac62_summary_counts_stored_reviews_of_a_window` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_review_recheck.py::test_srv_ac63_recheck_prints_the_moves_and_writes_nothing` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_review_refusals.py::test_ssn_ac11_one_denied_event_per_refused_call` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_review_observations.py::test_srv_ac61_show_lists_each_dropped_observation` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_review_observations.py::test_a_kept_out_of_reach_observation_reaches_the_loop_as_any_other` |

## What reaches the loop (AC 9)

A kept `judge_out_of_reach` observation takes the paths every kept observation takes, and no other:

- It corroborates a model-free finding of its unit (SRV-B7), which then carries `review:judge_out_of_reach`. With no such finding, one observation records nothing.
- Kept on one unit in enough sessions of a run (SRV-B26) or in enough runs (SRV-B32), it is the finding `review_repeat:judge_out_of_reach` of class `fault`. SRV-B28 gives that finding to the proposer and files it by the existing path.

No filing rule is added and the loop's cause codes are unchanged. `judge_view` is not a patch class in `improve/proposals.py`, and widening a judge's view set is classed `weakening` there, which only a person may make. The loop may therefore be unable to author a proposal for `review_repeat:judge_out_of_reach`.

## The tool audit and the refusal count (limit and follow-up)

The tool audit counts refusals from the events this change touches: `audit/history.py` takes one refusal for each `denied` row of a session's activity journal, without reading the raw stream, and `audit/surface.py` counts those per tool and per class. A new `claude` session writes one row for a refused call whose report carries a call id, so the audit counts it once.

A stored session with the doubled events is still counted twice there, in the matrix, in the per-class counts and in the per-unit refusals of the history report. While such sessions are in the window, `refusals-by-class` (TSA-B11) can fire on an average that is up to twice the real one. The audit is out of this task's scope and is not changed. Follow-up: make the audit's history count a stored refused call once, as the digest does (SRV-B56).

TSA-B2, TSA-B6, TSA-B9, TSA-B11 and TSA-B12 are not made false. The audit derives a judge's grant from the judge's `tools` or its read-only view set, and reads the start tool list from the journal; this change alters neither.

## Review findings fixed

The review sent three blocking findings back. Each new or changed case was seen failing before its fix.

- Finding 1: an MCP view a judge called is no longer listed as unused, in a digest or in a view (`test_review_unit_declaration.py::test_srv_ac64_a_called_mcp_view_is_not_unused`).
- Finding 2: a reader's and a sub-workflow judge's judgement record is now found, and the declarations hold each sub-workflow unit's judge views under `<unit>/<child unit>` (`test_srv_ac64_a_sub_workflows_judge_has_its_own_tools`, `test_srv_ac64_a_reader_of_a_run_has_the_views_its_judgement_records`, `test_srv_ac64_a_reader_of_a_map_item_finds_its_judgement`).
- Finding 3: `improve review show` gives the turn of a dropped observation that cited it as digits (`test_review_observations.py::test_srv_ac61_show_lists_each_dropped_observation`).

Finding 5 does not block and is not changed: SRV-B57 does not say why only web addresses are read as the sign of a missing kind of tool.

The second review's two points:

- A review stored without `view_turns` may have had its earliest turns cut for size. The re-check now counts an observation that would be kept only if such a turn was held as `view_unknown`, apart from `not_checked`, in the text and in `--json` (new SRV-B64 and SRV-AC66, `test_review_recheck.py::test_srv_ac66_a_turn_a_stored_review_cannot_show_it_held_moves_nothing`). A turn counts as held when it is at or after a turn a kept observation cites, or when the view's stored size (`view_chars` of the latest review's evidence) left room for the session's longest turn under the cap those reviews had. A record with `intent_cut` held no turn, so its observations stay dropped and are not `view_unknown`.
- SRV-B57 is restated: a call outside the workspace is a limit only when it was refused or failed. A judge that read a granted folder with success is no longer kept on that alone; with a refused call it is (`test_review_observations.py::test_srv_ac60_a_judge_that_could_not_reach`). The three judges of the re-check test each have one refused call and still move to kept.

Limit of SRV-B64: it errs towards `view_unknown`. An old view within the longest turn plus 4,000 characters of the cap, a review whose evidence is pruned or was overwritten by a later review of the session, and a session whose logs are pruned do not show which early turns they held, unless a kept observation does.

A further limit of criterion 1, noted by the review and not changed: `run/tool_access.py::capability_of` does not match an MCP server name that holds `_`, so such a view is left out of a judge's listed tools.

One more limit of the same kind, not changed: the kept notes the proposer reads (`review.kept_notes`) still skip the review of a sub-workflow child's session, as they did before this task.

## Verification

The four commands of the plan are run through the preview after this report is written, and the gate runs them itself. In an earlier visit a preview failed on `mypy`, passed `ruff check` and left both `pytest` commands to the gate. What was seen:

- `cd plugins/tempergraph/engine && python -m pytest`: the whole suite was not run by any phase. The phases ran their own test files, each new test seen failing first. After the join's edits, `test_review_refusals.py`, `test_review_unit_declaration.py`, `test_review_observations.py` and `test_review_recheck.py` ran together: 38 passed.
- `cd plugins/tempergraph/engine && ruff check src tests`: passed in the first preview, before the one-line `mypy` fix.
- `cd plugins/tempergraph/engine && mypy`: the first preview found one error that phase p4 had introduced in `cli/improve_review.py` (iterating a value typed as possibly `None`). After the fix it reports no issues in 275 files, and `test_review_recheck.py` and `test_review_observations.py` ran again: 13 passed.
- The gate's first attempt failed `ts-code-named` at AC 2 and started no command: the multi-line `parametrize` decorator stood between the test and the comment that carries its ids. In the three test files with such a test, the comment now stands directly above the `def` line, and the four files ran again: 38 passed.
- After the second attempt's review, the tag `AC 1` was removed from the view's refusal test, and the out-of-reach test gained a case where a refused call is the only limit. `test_review_refusals.py` and `test_review_observations.py` then ran: 19 passed.
- After the review findings were fixed, `test_review_unit_declaration.py`, `test_review_observations.py`, `test_review_refusals.py` and `test_review_recheck.py` ran together: 45 passed. No other test file was run for those fixes, although they touch `improve/record.py`, which every run's exit calls.
- The gate then failed `ts-code-realpath` on two fixtures that no writer produces. The path outside the workspace is now the one `input_summary` gives. The stored reviews written by hand now have one of two shapes: with reason words and view turns, or with neither, after their `review_planned`. In the re-check test the kept observation that moves to dropped is stored by a real `review.run`, and its fact stops holding because the test then lowers `digest.judge_read_share`. After this, with one spacing fix in `improve/review.py`, the same four files ran again: 45 passed.
- The gate's next attempt failed `ts-code-realpath` on the AC 9 test, which wrote a finding by hand with the cause `tool_access`, a form no writer produces. The finding now comes from a stand-in run whose step is refused a tool and ends `BLOCKED`, so the run's exit writes `tool_access:undeclared_tool` itself. `test_review_observations.py` then ran: 13 passed.
- `cd site && python -m pytest`: not run before the gate.
- For the second review's two points, the new and changed cases were run first and five failed (the granted folder read was kept; `view_unknown` did not exist). After the change `test_review_recheck.py`, `test_review_observations.py`, `test_review_refusals.py`, `test_review_unit_declaration.py` and `test_session_review.py` ran together and all passed.
- `python .github/check-versions.py --base origin/main --head HEAD` (named by the request, not by the plan): passed for 5 plugins, over the committed phases.

## Deviations

- Row 4.7: the change note `E0.13.0-10` has kind `added`, not the row's `behaviour`, because the request asks for one `added` note written for a user. The difference lies in the plan's row.
- Row 3.2: the test has one case the row does not list, a refused call as the only limit, because the listed refused-call case also reaches outside the workspace and would pass without the refused-call check.
- Row 2.3: `improve/record.py` also declares the judge views of sub-workflow units, which the row does not list; without it a child's judge with no judgement record read "not known" (finding 2).
- Row 3.9: `improve review show` now reads the review folder with its subfolders. A sub-workflow child's session key names a folder, so `show` listed none of its observations, kept or dropped, which acceptance criterion 4 does not allow (`test_review_observations.py::test_srv_ac61_show_lists_the_drops_of_a_sub_workflows_session`).
- Row 3.8: `run` calls the new `review.reason` through the alias `_drop_reason`, because its `reason` parameter hides the name.
- Row 4.4: phase p4 took every logged turn as the view's turns for a record with neither `view_turns` nor an earlier `review_planned`, which the row does not state. The join removed that fallback: such a record now counts as `view_unknown`. The engine writes `review_planned` before every `review_done`, so records it wrote are unaffected.
- Rows 4.4 and 4.5, after the second review: the row takes all of the plan's slices as the view's turns, and the plan's "Lines left to the plan" says a cut view cannot be told apart. The re-check no longer does so (SRV-B64), and `moves[]` and the text gain `view_unknown`. `improve/review.py` holds the new test of an old view's size, because it alone of the two modules may read the review evidence. The spec `review-observations`, which no row names, is edited: SRV-B57 and SRV-AC60 restated, SRV-B64 and SRV-AC66 added.
- Row 4.2: the kept observation whose fact does not hold is a `judge_trusts_report`, and `show` lists the observations that would move to kept as `not_recorded`, because a review stored before this change holds no reason word.
- The join fixed three missing spaces around `=` and after a comma in `cli/improve_review.py` (rows 3.10, 4.5) and `improve/digest.py` (rows 2.4, 3.5).
- Phase p1 ran only `test_review_refusals.py`, and none of `tests/test_claude_executor.py`, lint or types.
- Phases p2 and p3 ran `ruff check` and `mypy`, and phase p4 ran `ruff check` on its code, although the plan's verification commands belong to the code step's last run.

## Specs read outside the plan's front matter

None of these is made false by the change: `executor-claude-code` (ECC-B11), `budgets-and-failures` (BUD-B18), `executor-agent-sdk`, `gate-and-human`, `tool-surface-audit`, `proposal-judge`, `improvement-proposals` (PRP-B14), `local-observability-store`, `engine-cli`, `unverified-session-end` (SRV-B50), `judge-read-share`, `loop-failure-facts`, `repeat-classes`, `artifact-lens`, `loop-summary-and-review-retries`, `independence-guard`, `run-events`, `tool-host` and `cause-prebinding`. The monitor mod's specs name nothing the change touches.
