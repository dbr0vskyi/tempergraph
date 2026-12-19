# Code report: ag2b

The plan is built except for one stop: the pause that a soft denial gives offers no grant (criterion 3). Row 2.2 is left unmarked and the plan's status stays `in-progress`; see Deviations and the last section.

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_every_observed_fixture_gets_one_outcome_with_a_class_word_AGO_AC1_AC1` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_clean_success_is_ok_and_marks_nothing_AGO_AC4_AC2` |
| AC 3 | open | The gate pauses with cause `tool_access`, spends no retry, no infra try and no backoff (`plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_soft_denial_pauses_for_tool_access_and_spends_nothing_AGO_AC5` passes), but the pause entry for the denied name `Bash` is class `unclassified` with the fix "retry with --feedback naming the permitted way, or stop" and offers no grant, so the stop clause of the criterion applies |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_deny_rule_is_a_failed_tool_call_that_keeps_the_session_ok_AGO_AC6_AC4` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_an_observed_error_result_is_a_model_failure_named_by_the_tools_wording_AGO_AC7_AC5` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_an_invalid_invocation_is_not_a_stream_with_no_output_AGO_AC8_AC6` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_plain_text_is_not_the_no_result_of_a_stream_AGO_AC9_AC7` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_a_stream_with_no_result_is_named_by_what_it_held_AGO_AC10_AC8` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_the_sign_in_and_quota_wordings_are_assumed_and_only_a_failed_session_is_limited_AGO_AC13_AC9` |
| AC 10 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_failure_of_no_known_kind_is_retried_within_the_budget_and_then_asks_a_person_AGO_AC12` |
| AC 11 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_class_word_has_a_row_and_each_row_is_one_constant_AGO_AC15` |
| AC 12 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_an_outcome_starts_no_process_and_reads_no_clock_or_file_AGO_AC2_AC12` |
| AC 13 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_reads_the_new_fixtures_AC13_EAG_AC3` |
| AC 14 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_every_new_test_carries_a_criterion_id_AGO_AC1_AC14` |
| AC 15 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_the_outcome_specs_stay_within_the_length_limit_AGO_AC15_AC15` |
| AC 16 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_one_change_note_says_the_outcome_is_named_in_a_test_only_AGO_AC1_AC16` |
| AC 17 | done | `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_every_test_file_of_the_verification_exists_AGO_AC1_AC17` |

## What the criteria ask the report to state

- Carrier of the soft denial (criterion 3): `error_kind` `denied`, class `soft_denial`, `ok` false. Gate result with the `antigravity` capabilities: `escalate` is `tool_access`, one step session, no sleep call. The entry for `Bash` is `{capability: None, class: unclassified, fix: "retry with --feedback naming the permitted way, or stop"}`: `capability_of(ANTIGRAVITY, "Bash")` is none, so the pause names no grant. The grants would be offered only if the denied name were the tool's own name (`run_command`, Open question 3 option b), which changes EAG-B26 and the denied-name assertion of `test_antigravity_stream.py`. That is the owner's choice and is not made here.
- Deny rule (criterion 4): class `tool_failed`, `ok` true, no error kind, the failed call kept as (tool name, error type) read from typed fields only (`write_to_file`, `TOOL_ERROR`); a different message gives an equal outcome. A workflow cannot tell a deny rule from another failed tool call without reading the message text, and the function reads none.
- Error result (criterion 5): `error_kind` `model`, so by BUD-B1 it spends the retry budget; the class word (`unknown_conversation`, `unknown_model`, `unlisted_error`) is a label from the result's fixed wording and changes no mark. The one place text changes a mark is the assumed sign-in wording (`auth`); the quota wording sets `usage_limit` and keeps `model`. An error result with no `init` line is not `no_output`.
- Stop reason (criterion 8): a fourth input, `stop_reason` (the launcher's `KillReason` or none). A process the engine stopped with no result line is `engine_stop`, `partial` true, no infra cause, no error kind.
- Ruling for G5 and U2 (proviso): `unknown` carries `invalid_invocation`, `not_stream_output` and `unrecognised`. The fixture `test_a_failure_of_no_known_kind_is_retried_within_the_budget_and_then_asks_a_person_AGO_AC12` shows each of them is never accepted, spends no infra try, is rerun at most `retry_budget` (2) times and then pauses with kind `budget` for a person; with `on_fail: stop` it stops at the first failure. I read that as "asked, not retried without end", so no word is missing and none was added to `ErrorKind`.
- A result built from a session whose `init` line lists fewer tools than the step declares (the observed `s01` stream shortens its list with `<more>`) pauses with `tool_access` (`missing_at_start`) before its error kind is read; the gate fixture for `unrecognised` therefore uses a hand-written stream with no `init` line.
- Each new test fails on the base because `classify_outcome`, `Outcome`, `CLASSES`, `SHAPE_ROWS` and the three fixtures do not exist there.

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_stream.py tests/test_antigravity_shapes.py tests/test_antigravity_containment.py tests/test_antigravity_classify.py tests/test_antigravity_gate.py …` (the plan's full list): the five antigravity files passed as plain runs (92 tests); the full list is the preview's run.
- `cd plugins/tempergraph/engine && ruff check src tests` and `cd plugins/tempergraph/engine && mypy`: the preview's run.

## Deviations

- Row 2.2 is unmarked and the plan's status stays `in-progress`: the soft denial's pause offers no grant (criterion 3), and the plan says the code step stops there. Rows 1.1 to 1.5, 2.1, 2.3 and 2.4 are built and marked; 2.1, 2.3 and 2.4 were built before the stop was reached and do not depend on its answer, except that option b would change the denied-name carrier.
- Phase 1's test file includes the check that every row equals the same-keyed entry of `SHAPE_ROWS`, which exists only after row 2.3; the phase 1 marks were written after the file passed with row 2.3 in place.
- The class word of an error result is read from the result's text, and the first error line is read only for the invalid-invocation wording (AGO-B5, AGO-B8 to AGO-B11, AGO-B17, AGO-B18 as the spec states them); the plan's text on row 2.3 says the two assumed wordings are read from the error line, the spec says the result's text, and the spec wins.
- The AC 12 tests that the module text holds none of the refused words, and that no module outside `executors/` imports it, are not written again: `tests/test_antigravity_containment.py` (unchanged) holds both and runs in the same command. The registry and constants check is in `test_antigravity_classify.py`.
- `test_eleven_observed_scenarios_and_three_assumed_files_exist` of `test_antigravity_shapes.py` is renamed `test_fourteen_observed_scenarios_and_three_assumed_files_exist` with its list; one more edit than the plan lists: the privacy scan reads three more files and `shapes()` reads the one `<text>` stream line as `plain_text_output`, as row 1.1 says.
- The assumed rows' exit codes (124 for a timeout, 137 for a killed process, 130 for an interrupted one) are proposals, marked so in the table; no class depends on them.

## Specs read outside the plan's front matter

- `plugins/tempergraph/docs/specs/published-run-rows.spec.md`, `executor-claude-code.spec.md`, `executor-messages-api.spec.md`: found by a search for the names the change gives (`no_output`, `fixtures/agy`); none states a rule the change touches.

## Blocked

The owner decides how criterion 3's "offering the grants" is read: (a) accept that the pause for the display name `Bash` offers the `--feedback` fix only, and mark row 2.2 and the plan completed; or (b) carry the tool's own name for a denied action, which changes EAG-B26 and `test_antigravity_stream.py` line 280.
