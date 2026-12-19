# Code report: ag2c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_each_observed_fixture_has_the_class_word_of_its_table_row_AGO_AC1_AC1` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_clean_success_is_ok_and_marks_nothing_AGO_AC4_AC2` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_the_pause_of_a_soft_denial_offers_the_feedback_fix_and_no_grant_RST_AC8_AC3` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_deny_rule_is_a_failed_tool_call_that_keeps_the_session_ok_AGO_AC6_AC4` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_an_error_result_of_another_text_is_unlisted_and_spends_the_same_counter_AGO_AC7_AC5` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_an_invalid_invocation_is_not_a_stream_with_no_output_AGO_AC8_AC6` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_plain_text_is_not_the_no_result_of_a_stream_AGO_AC9_AC7` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_stream_with_no_result_is_named_by_what_it_held_AGO_AC10_AC8` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_an_expired_sign_in_pauses_at_once_and_spends_no_counter_AGO_AC14` |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_failure_of_no_known_kind_is_retried_within_the_budget_and_then_asks_a_person_AGO_AC12` |
| AC 11 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_rows_of_criterion_11_are_present_with_their_status_AGO_AC15_AC11` |
| AC 12 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_nothing_is_registered_AGO_AC1_AC12` |
| AC 13 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_reads_the_new_fixtures_AC13_EAG_AC3` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_shapes.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py`: the phase's own run passed, 71 tests, with the three new tests among them. The full verification commands were run once through the preview (see the end of the session).

## Deviations

- None. No source file and no spec changed. Rows 1.1 to 1.3 are guard rows: the behaviour was built by run ag2b, so the new tests pass at the base commit. Specs outside the plan's front matter were not read for this change, since no source file changed.
- Criterion 3 is read as the caller adjusted it (reading (a) of the hand-off): the pause offers the feedback fix, not a grant.
