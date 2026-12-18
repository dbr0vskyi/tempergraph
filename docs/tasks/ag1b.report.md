# Code report: ag1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac12_scenario_2_through_summarize_gives_call_tools_session_and_tokens` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_parser_reads_the_table_the_way_each_row_says_EAG_AC3` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac11_every_bad_line_gives_a_record_of_reason_and_length_and_no_text` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac16_success_error_unknown_status_and_the_plain_form_give_a_result` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_module_exists_and_nothing_imports_it` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac14_secret_like_strings_are_scrubbed_in_every_text_an_event_carries` |

Sub-criteria 1a, 1b, 4a, 4b and 4c are carried by tests of `test_antigravity_stream.py` that carry EAG-AC12, EAG-AC13, EAG-AC16 and EAG-AC15 in their names (the pairing by step index, the one tool-name table, the denied events, the null session id on an empty conversation id, the cumulative usage of scenario 9).

## Verification

- Phase 1: `tests/test_antigravity_shapes.py` passed, 10 tests (11 after this visit's added test, see Deviations).
- Phase 2: `tests/test_antigravity_stream.py` passed, 18 tests.
- Phase 3: `tests/test_antigravity_containment.py` passed, 4 tests.
- After this visit's test edits the three files together passed (33 tests, `-n 0`).
- The plan's three commands (the pytest list, `ruff check src tests`, `mypy`) are run through the preview; the pytest list is left to the gate.

## Deviations

- Row 3.1: the `EXECUTOR_NAMES` assertion was tightened to the exact base tuple, to match the row's wording "unchanged from the base" (phase 3 note).
- Rows 1.12 and 3.2: the fixture `s10-plain-json.json` and the entry `E0.12.1-15` already existed from earlier visits and matched their rows, so they were only marked.
- `tests/test_antigravity_containment.py`: a nested `if` (SIM102) in the source scan was merged into one condition with the same meaning.
- Row 1.1 (`tests/test_antigravity_shapes.py`): the gate found that the file passed without the change, since the table, the fixtures and the classifier are all test-side. This visit added `test_the_parser_reads_the_table_the_way_each_row_says_EAG_AC3`, which reads each table row's fixture lines through `executors/antigravity.py` and checks the parser's tool-name table and the reason it records for each row; it fails without the module. The module docstring of the file no longer says it reads no parser. The row's `Guard` cell is unchanged.
- The tests that the rows AC 1, AC 3, AC 4, AC 5 and AC 6 name now carry `AC <n>` in a comment, beside their EAG ids.
- Specs read beyond the plan's front matter: none beyond those the plan names; no spec is made false by this change (no source outside `executors/antigravity.py` changed).
