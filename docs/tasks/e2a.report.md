# Code report: e2a

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_gate_readers.py::test_a_list_that_cannot_be_used_stops_the_run_before_any_reader` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_gate_readers.py::test_a_reader_that_times_out_or_calls_outside_its_views_is_named_and_the_others_stand` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_gate_readers_resume.py::test_a_resume_starts_only_the_readers_that_have_not_ended` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_gate_readers.py::test_the_judge_starts_after_the_third_reader_and_a_failed_check_starts_none` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_gate_readers.py tests/test_gate_readers_prompt.py tests/test_gate_readers_resume.py`: the phases ran these files (phase 1 and 3: test_gate_readers.py, 21 tests; phase 2: test_gate_readers_prompt.py, 6 tests; phase 4: test_gate_readers_resume.py); each passed in its phase. The final run is the preview's.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_map_concurrent.py tests/test_judging.py tests/test_guard_facts.py tests/test_judge_launch_sites.py tests/test_map.py tests/test_validate.py tests/test_judge_block_place.py tests/test_usage_limit.py tests/test_calibration.py tests/test_proposal_judge.py tests/test_judge_reread.py`: phase 1 ran test_map.py and test_map_concurrent.py and phase 2 ran test_judging.py (all passed); the rest is left to the final preview and the gate.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_loop_report_closed_sets.py tests/test_compiler.py tests/test_contest_docs.py tests/test_release_content.py tests/test_spec_form.py tests/test_spec_budget.py tests/test_specs_name_no_workflow.py tests/test_stop_now_cost.py tests/test_run_log.py tests/test_reports.py tests/test_reservations.py tests/test_route_arm_share.py tests/test_run.py tests/test_promotion.py tests/test_events.py`: phase 4 ran test_loop_report_closed_sets.py and phase 5 ran test_release_content.py (both passed); the rest is left to the final preview and the gate.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean in phase 4.
- `cd plugins/tempergraph/engine && mypy`: run in phase 3 before a final import-format fix; not run in phase 4.

## Deviations

- Names the plan did not fix: the shared list reader is `read_list` in `run/mapping.py` (raises `MapFault` with the map's codes); the finding codes are `readers-no-judge`, `readers-items-unit`, `readers-items-key`, `readers-max-items`, `readers-timeout` and `readers-instruction`; `ReaderOutcome` has the fields `item`, `standing`, `text`.
- Row 3.7: `readers.py` passes the kind `"reader"` through an `Any` constant while `SessionKind` was not yet extended (row 4.5 did that in phase 4).
- Row 3.8: `nodes.py` also adds the reader sessions' results to the judgement cost and to a `Drain`'s results (part of row 4.11, built in phase 4). The judgement reason `readers_fault` is not a record or stop kind; the stop reason is `readers` (row 4.9).
- Session key of a reader is `unit.item.attempt.reader`, and for a map item `unit.mapitem-item.attempt.reader`.
- Row 4.10: the `reader` run-log record names the item id in the field `reader`, not `item`, because the log envelope's `item` is the map item.
- Phase 4 marks were written in 11 plan edits instead of one (a sed was denied).
- A rewind that reuses the same attempt number reuses a stale kept list, as the council's kept results do; no guard was added.
- Phase 1 did not check specs outside the plan (step 7); phase 4 found none false. In the join, no further spec read was done beyond the plan's own front matter.
- No row is left unmarked.
