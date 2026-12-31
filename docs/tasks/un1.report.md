# Code report: un1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_record_holds_reason_and_no_text_cad_ac2` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_reasons_and_fields_cad_ac1` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_cli.py::test_analyses_counts_by_cause_kind_cad_ac5` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_second_session_cad_ac3` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_cause_analysis.py::test_refusal_order_and_one_reask_hold_can_ac8` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_proposer_brief.py::test_with_no_recorded_cause_a_change_is_for_the_clusters_own_cause_or_none_pbr_ac8` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_cli.py::test_author_is_read_from_the_caller_cad_ac4` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_cause_analysis_diagnosis.py::test_every_cad_criterion_is_carried_and_specs_fit_cad_ac1_to_ac5` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest tests/test_cause_analysis.py tests/test_cause_analysis_cli.py tests/test_cause_analysis_diagnosis.py tests/test_analysis_case_isolation.py tests/test_gate_judgement_files.py tests/test_loop_analysis_result.py tests/test_defect_records_finding.py tests/test_cause_rates_cli.py tests/test_improve_reads_once.py tests/test_proposals.py tests/test_proposer_brief.py tests/test_loop_own_proposals.py tests/test_claude_executor.py`: the phases' own runs of `test_cause_analysis.py`, `test_cause_analysis_cli.py`, `test_cause_analysis_diagnosis.py`, `test_proposals.py` and `test_proposer_brief.py` passed; the full command is run by the preview and the gate.
- `cd plugins/tempergraph/engine && python -m pytest tests/test_spec_form.py ... tests/test_provenance.py` (second list of the plan): run by the preview and the gate.
- `cd plugins/tempergraph/engine && ruff check src tests`: run by the preview and the gate.
- `cd plugins/tempergraph/engine && mypy`: run by the preview and the gate.

## Deviations

- None in the rows: every row of the plan carries its mark and its change is in its file.
- The plan is inconsistent with itself in two places, both left as written (the code step edits no plan text): row 3.2 and the plan's hand-off section (the line on tests that pin old shapes) say `no_cause_sentence(None)` in `tests/test_proposals.py` "stays true", while row 3.5 changes that expectation to `no_cause_sentence(None, CLUSTER["cause"])`. Row 3.5 is the one built, because criterion 6 changes the proposer's prompt with no cause recorded.
- Review finding (`ts-rev-blockers`, `analysis.py` line 206): the branch of `diagnose_reply` that sorts an unreadable sub-cause as a `pair` fault did not check that `remedy_class` is a string, so a sub-cause with `remedy_class` `5` or `null` and every other part valid was given the reason `pair` and not `field_type` (CAD-B2). The branch now checks `isinstance(raw["remedy_class"], str)`. `test_reasons_and_fields_cad_ac1` gained three cases (`remedy_class` `5`, `remedy_class` `null`, and a string pair that CAN-B18 does not allow, which stays `pair` with field `sub_causes`); the first two failed before the fix with `pair`. `tests/test_cause_analysis_diagnosis.py` and `tests/test_cause_analysis.py` pass with `-n 0`.
- Review finding (`ts-code-tests`, `test_cause_analysis_cli.py`): the help check of CAD-AC5 (`test_improve_help_names_analyses_cad_ac5`) only looked for the word `analyses` in the output of `improve --help`, which the help of `analyse` also holds. It now matches the action's own entry (a line that starts with `analyses` and its help text). `tests/test_cause_analysis_cli.py` and `tests/test_cause_analysis_diagnosis.py` pass with `-n 0`.
- Review verdict (`review_verdict`, back to code), three findings:
  - Finding 1: `improve analyse` no longer refuses `--relayed`. The refusal is out of `cli/improve.py`; a relayed call is recorded under the author its caller's kind gives, as `improve propose --patch` records it (PCI-B7). CAD-B7 gained a third scenario for it and its first sentence says "with `--relayed` or without it", CAD-AC4 names the relayed case, and the `Depends on` row of `caller-provenance.spec.md` lists PRV-B14. `test_a_relayed_call_is_recorded_under_the_callers_author_cad_ac4` in `tests/test_cause_analysis_cli.py` replaced `test_analyse_refuses_a_relayed_call_prv_b14` (row 2.4): it failed before the change with exit 2 `relay_not_applicable`, and a host marker and a terminal, each with `--relayed`, now write `agent` and `person`, the record equal to the one of the call without it. The guide (`improving-workflows.guide.md`) and the 0.14.0 change note drop the refusal.
  - Finding 2: CAD-B2 now says that `keys` concerns the block itself and that an entry of `candidates` or `sub_causes` that lacks a key or holds another reads as `field_type`; the third scenario of CAD-B3 adds the extra-key candidate case (field `candidates`), which the code and `test_reasons_and_fields_cad_ac1` already pin.
  - Finding 3: the heading of CAN-B1 reads "A call starts an analysis"; no other line of CAN-B1 changed.
  - The plan is not edited, so its rows 2.4 and 2.9 still describe the old refusal ("exits 2 `relay_not_applicable`", "a call with `a.relayed` raises `_usage`"): the plan is at fault there, and both rows keep their marks.
  - The three test files `test_cause_analysis_cli.py`, `test_cause_analysis_diagnosis.py` and `test_cause_analysis.py` pass with `-n 0` after these edits.
- Specs outside the plan's front matter: this visit read none beyond the plan's own list (`proposal-case-isolation.spec.md` and `loop-analysis-result.spec.md` are named in the plan's hand-off section as read and unchanged).
