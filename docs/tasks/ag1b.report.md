# Code report: ag1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac12_scenario_2_through_summarize_gives_call_tools_session_and_tokens` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_fixture_line_is_named_by_a_row_that_shows_it_EAG_AC3` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac11_every_bad_line_gives_a_record_of_reason_and_length_and_no_text` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_stream.py::test_eag_ac16_success_error_unknown_status_and_the_plain_form_give_a_result` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_containment.py::test_registry_and_constants_hold_no_antigravity_executor` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_observed_text_values_are_placeholders_words_or_fixed_wording_AC6` |

Sub-criteria 1a, 1b, 4a, 4b and 4c are carried by tests of `test_antigravity_stream.py` that carry EAG-AC12, EAG-AC13, EAG-AC16 and EAG-AC15 in their names (the pairing by step index, the one tool-name table, the denied events, the null session id on an empty conversation id, the cumulative usage of scenario 9).

## Verification

- Phase 1: `tests/test_antigravity_shapes.py` passed, 10 tests.
- Phase 2: `tests/test_antigravity_stream.py` passed, 18 tests.
- Phase 3: `tests/test_antigravity_containment.py` passed, 4 tests.
- The plan's three commands (the pytest list, `ruff check src tests`, `mypy`) were previewed: the first preview failed on `ruff check` (see Deviations), the pytest list was left to the gate, `mypy` ran.
- `ruff check src tests`: passed after the fix.

## Deviations

- Row 3.1: the `EXECUTOR_NAMES` assertion was tightened to the exact base tuple, to match the row's wording "unchanged from the base" (phase 3 note).
- Rows 1.12 and 3.2: the fixture `s10-plain-json.json` and the entry `E0.12.1-15` already existed from earlier visits and matched their rows, so they were only marked.
- Specs read beyond the plan's front matter: none beyond those the plan names; no spec is made false by this change (no source outside `executors/antigravity.py` changed).
- `tests/test_antigravity_containment.py`: the preview showed `ruff check` failing (SIM102, a nested `if`) in the source scan; I merged the two conditions into one `if` with the same meaning. `test_antigravity_containment.py` passed again (4 tests) and `ruff check src tests` passed.
- No other deviation.
