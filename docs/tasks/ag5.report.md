# Code report: ag5

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac1_each_probe_row_names_its_version_date_and_source_and_nothing_is_seen_on_1_6_4` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_tools.py::test_agt_ac3_no_name_of_either_set_is_mapped_two_ways` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_tools.py::test_agt_ac4_the_never_granted_list_is_the_spec_list_with_a_reason_each` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_command.py::test_eag_ac19_a_planted_sign_in_is_not_copied_linked_or_carried` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_every_status_cell_states_version_and_date_or_a_source_EAG_AC21_AGO_AC13_AGO_AC15` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac6_the_records_stand_beside_each_other_and_hooks_stay_an_open_question` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_privacy_scan_finds_a_planted_value_of_each_kind_EAG_AC22` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac8_each_spec_of_the_executor_stays_within_400_lines_and_30_720_bytes` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_command.py tests/test_antigravity_tools.py tests/test_antigravity_records.py tests/test_antigravity_shapes.py tests/test_version_places.py tests/test_release_content.py -n 0`: the phase's own run on this visit, every test passed (the new EAG-AC19 test included). The rest of the plan's list, `ruff check src tests` and `mypy` are run through the preview and by the gate.

## Deviations

- This visit built the rows the trip back to the plan emptied: the test of EAG-AC19 (row 3.2) and EAG-AC19 in the proof list of E0.14.0-9 (row 3.3). Rows 1.1, 2.1, 2.2, 2.3 and 3.1 hold their earlier content and were marked again, because the plan had emptied their cells; their files were changed by earlier visits of the code step.
- The EAG-AC19 test passes at the base commit as well as now, because the builder already makes, copies and links nothing and carries no sign-in; the plan's row 3.2 states this ("decides today what the code that launches a session does"). No home is built in this repository, so the home clause of EAG-AC2 is left to ag4, as the plan says.
- AC 4 names the EAG-AC19 test as its public-entry test (the command builder); the wording of the credential route is tested by `test_antigravity_records.py::test_eag_ac20_the_credential_note_says_what_was_seen_and_what_was_not`.
- Row 3.1: the plan says the new decision record "has the status `proposed`". The record holds no status text (the decision rule says a record's own status is not read), and no row edits a record, so `test_antigravity_records.py` does not assert a status. It asserts the two pointer lines, "does not replace" and P-AG-11 instead. The plan is at fault on this point.
- Row 3.1 and the others use `Path(__file__).resolve().parents[4]` for the repository root; the plan's `parents[3]` is the `plugins` folder.
- Row 2.1: the existing test `test_the_rule_denied_row_is_observed_with_no_wording_AGO_AC17` compared a Status cell to `observed (scenario 6)`; it now compares it to the version-and-date form read from the README, because row 2.4 changes that cell. No other existing assertion was changed.
- Row 2.2: the drive-letter pattern requires a single letter before the colon (`(?<![A-Za-z0-9])[A-Za-z]:\\`), because the plain form matched `models:\n` in two observed fixtures. A long run of hex digits is reported as a hex key only, not also as a base64 key.
- Row 2.4: the fact behind each assumed row's source was taken from the rows of the research note read (A4 to A8, A28, A33, A36, A37, A39); `result_timeout`, `exit_timeout` and the others with no row that holds their wording say `hand-written, proposed wording`.
- Earlier visits: `spec_never_granted()` in `test_antigravity_tools.py` was fixed to take the first colon outside a code span; no assertion changed. On the first visits no tool could run, so "see it fail first" was not observed for those tests; `test_antigravity_tools.py` fails at import against the base, because the names it imports did not exist before row 1.2.
- Specs outside the plan's front matter were not searched for behaviours that the source changes make false; the changed source files give nothing to someone outside (a constant in the capability table that no verb prints, and the stream reader's mapping, which keeps its three names).
