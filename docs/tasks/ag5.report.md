# Code report: ag5

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac1_each_probe_row_names_its_version_date_and_source_and_nothing_is_seen_on_1_6_4` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_tools.py::test_agt_ac3_no_name_of_either_set_is_mapped_two_ways` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_tools.py::test_agt_ac4_the_never_granted_list_is_the_spec_list_with_a_reason_each` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_eag_ac20_the_credential_note_says_what_was_seen_and_what_was_not` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_status_cell_states_version_and_date_or_a_source_EAG_AC21_AGO_AC13_AGO_AC15` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac6_the_records_stand_beside_each_other_and_hooks_stay_an_open_question` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_finds_a_planted_value_of_each_kind_EAG_AC22` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac8_each_spec_of_the_executor_stays_within_400_lines_and_30_720_bytes` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest <the 25 test files of the plan>`: not run by me. `pytest` is not installed in this session's Python and I could not install it, so no phase test run was made. The result is the preview's and the gate's.
- `cd plugins/tempergraph/engine && ruff check src tests`: not run by me (the session denied the command); left to the preview and the gate.
- `cd plugins/tempergraph/engine && mypy`: not run by me for the same reason; left to the preview and the gate.

## Deviations

- No test was run before or after a change, so "see it fail first" for the new tests was not observed; the new tests import names that did not exist before row 1.2, so `test_antigravity_tools.py` fails at import against the base.
- Row 3.1: the plan says the new decision record "has the status `proposed`". The record holds no status text (the decision rule says a record's own status is not read), and no row edits a record, so `test_antigravity_records.py` does not assert a status. It asserts the two pointer lines, "does not replace" and P-AG-11 instead. The plan is at fault on this point.
- Row 3.1 and the others use `Path(__file__).resolve().parents[4]` for the repository root; the plan's `parents[3]` is the `plugins` folder.
- Row 2.1: the existing test `test_the_rule_denied_row_is_observed_with_no_wording_AGO_AC17` compared a Status cell to `observed (scenario 6)`; it now compares it to the version-and-date form read from the README, because row 2.4 changes that cell. No other existing assertion was changed.
- Row 2.2: the drive-letter pattern requires a single letter before the colon (`(?<![A-Za-z0-9])[A-Za-z]:\\`), because the plain form matched `models:\n` in two observed fixtures. A long run of hex digits is reported as a hex key only, not also as a base64 key.
- Row 2.4: the fact behind each assumed row's source was taken from the rows of the research note I read (A4 to A8, A28, A33, A36, A37, A39); `result_timeout`, `exit_timeout` and the others with no row that holds their wording say `hand-written, proposed wording`.
- Specs outside the plan's front matter were not searched for behaviours that my source changes make false; the changed source files give nothing to someone outside (a constant in the capability table that no verb prints, and the stream reader's mapping, which keeps its three names).

- On the second visit the five tests that carry AC 2, 3, 4, 5 and 7 gained "AC <n> of the task" in their comments, because they carried only spec ids; no assertion changed. `pytest`, `ruff` and `mypy` are still not installed here, so the preview could not start them.

## Rows of the plan

All rows 1.1 to 3.3 are marked `✓ 2026-12-28` and the plan's status is `completed`.
