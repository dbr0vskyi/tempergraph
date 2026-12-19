# Code report: ag1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac12_scenario_2_through_summarize_gives_call_tools_session_and_tokens` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_parser_reads_the_table_the_way_each_row_says_EAG_AC3` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac11_every_bad_line_gives_a_record_of_reason_and_length_and_no_text` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac16_success_error_unknown_status_and_the_plain_form_give_a_result` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_registry_and_constants_hold_no_antigravity` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac14_secret_like_strings_are_scrubbed_in_every_text_an_event_carries` |

Sub-criteria 1a, 1b, 4a, 4b and 4c are carried by tests of `test_antigravity_stream.py` that carry EAG-AC12, EAG-AC13, EAG-AC16 and EAG-AC15 in their names or comments (the pairing by step index, the one tool-name table, the denied events, the null session id on an empty conversation id, the cumulative usage of scenario 9). SSN-AC9 and SSN-AC10 are carried by `test_ssn_ac9_unreadable_and_unmapped_lines_push_no_event_and_the_result_still_comes` and `test_ssn_ac10_a_resumed_result_is_cumulative_and_a_one_call_result_is_not`.

## Verification

- Phase 1: `tests/test_antigravity_shapes.py` passed, 11 tests.
- Phase 2: `tests/test_antigravity_stream.py` passed, 20 tests.
- Phase 3: `tests/test_antigravity_containment.py` passed, 5 tests.
- The plan's three commands (the pytest list, `ruff check src tests`, `mypy`) are run through the preview; the gate runs them itself afterwards.

## Deviations

- Row 3.1: the `EXECUTOR_NAMES` assertion was tightened to the exact base tuple, to match the row's wording "unchanged from the base".
- Rows 1.12 and 3.2: the fixture `s10-plain-json.json` and the entry `E0.12.1-15` already existed from earlier visits and matched their rows, so they were only marked.
- `tests/test_antigravity_containment.py`: a nested `if` (SIM102) in the source scan was merged into one condition with the same meaning.
- Row 1.1 (`tests/test_antigravity_shapes.py`): the file passed without the change, since the table, the fixtures and the classifier are all test-side. `test_the_parser_reads_the_table_the_way_each_row_says_EAG_AC3` reads each table row's fixture lines through `executors/antigravity.py` and checks the parser's tool-name table and the reason it records for each row; it fails without the module. The row's `Guard` cell is unchanged.
- Rows 2.8 to 2.10 (trip back): the three ids `EAG-AC13`, `SSN-AC9` and `SSN-AC10` were added as comments on tests of `test_antigravity_stream.py`, with the fuller checks the rows name. No source file changed in this visit.
- The tests that the rows AC 1, AC 3, AC 4, AC 5 and AC 6 name carry `AC <n>` in a comment, beside their EAG ids. The four tests of `test_antigravity_containment.py` did not carry `AC 5` (only `SSN-AC5`); this visit added `AC 5` to each comment, with no change to an assertion.
- Specs read beyond the plan's front matter: none beyond those the plan names; no spec is made false by this change (no source outside `executors/antigravity.py` changed).
