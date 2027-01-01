# Code report: ec1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_check_evidence_record.py::test_a_run_stores_the_evidence_cut_once_and_the_judge_counts_the_whole_AC_1_AC_2_AC_5` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_check_evidence_record.py::test_a_run_stores_the_evidence_cut_once_and_the_judge_counts_the_whole_AC_1_AC_2_AC_5` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_detail.py::test_an_attempts_check_shows_how_much_evidence_was_left_out_CEV_AC3` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_check_evidence.py::test_cev_ac1_the_limit_stands_in_one_place_and_cites_cev_b1` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_check_evidence_record.py::test_a_run_stores_the_evidence_cut_once_and_the_judge_counts_the_whole_AC_1_AC_2_AC_5` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_check_evidence.py::test_cev_ac1_result_words_and_environmental_pass_through` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_check_evidence_record.py::test_the_two_specs_and_the_changelog_state_the_change_AC_7` |

## Verification

- Phase 1: `tests/test_check_evidence.py` and `tests/test_scrub.py` (`-n 0`): 11 passed.
- Phase 2: `tests/test_gate_readers_prompt.py`: 9 passed; `ruff check` on `judging.py` and that test file: clean.
- Phase 3: `tests/test_check_evidence_record.py` and `tests/test_detail.py`: passed.
- This visit: `tests/test_check_evidence_record.py` (`-n 0`): 6 passed, with the new `start`-level test.
- The plan's four verification commands were run once through `tempergraph self-check`; its result is the gate's evidence.

## Deviations

- Row 1.1: the secret-across-the-cut fixture has spaces around the key, because the scrubber's `\b` needs a word boundary; the assertion is unchanged.
- Row 1.2: the test builds a `CheckFinding` it then discards; harmless.
- This visit added one test to `test_check_evidence_record.py` (a file the plan already names, row 3.1) that runs a fixture gate through `start` whose check returns 20,000 characters. It reads the stored evidence from the run's checkpoint (one marker naming 12,040, at most 8,000 characters, head and tail facts present) and the judge's prompt captured by the stand-in judge (one marker naming 16,040, head and tail facts present, the middle fact absent). It carries AC 1, AC 2 and AC 5 through the public entry point. The tests that start at `normalise` and `render_judge` stay as lower-level cases.
- This visit tightened the AC 7 test to require the changelog entry's `proof` to be exactly `CEV-AC1`, `CEV-AC2`, `CEV-AC3`, `RDR-AC13`, as row 3.1 states.
- Step 7, search of other specs: read `run-events.spec.md` EVT-B28 (the `check` record's `evidence` is still the first line plus a 200-character clip; the change does not touch it) and `run-detail-document.spec.md` RDD-B9 (the attempt's `check` gains one key when evidence was cut; the keys it lists stay). Both stay true; no plan fault.
- The first preview of an earlier visit failed `ruff check` (an unused `Script` import in `test_check_evidence_record.py`, an unsorted import block in `test_detail.py`); both were fixed.
- No row is left unmarked.
