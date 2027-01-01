# Code report: aq1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py::test_a_session_on_the_quota_error_is_a_usage_limit_with_its_reset_AGU_AC4_AC1_AC2` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py::test_a_session_on_the_quota_error_is_a_usage_limit_with_its_reset_AGU_AC4_AC1_AC2` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_quota_session_pauses_with_its_reset_and_no_decision_AGU_AC5` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_executor.py::test_a_quota_result_with_no_error_output_is_not_a_usage_limit_AGU_AC2_AC1` |
| AC 5 | done | No test starts at a public entry point, because the table of shapes and the fixtures' README are documents and data that no command or request reads to produce a result; `plugins/tempergraph/engine/tests/test_antigravity_shapes.py::test_the_quota_row_is_observed_on_1_6_7_with_the_recorded_lines_AGU_AC6` holds the table, the fixture and the source constants together. |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_gate.py::test_a_quota_session_pauses_with_its_reset_and_no_decision_AGU_AC5` |
| AC 7 | done | No test starts at a public entry point, because the criterion is about the size and the ids of two documents, which no command or request produces; `plugins/tempergraph/engine/tests/test_antigravity_classify.py::test_the_specs_of_the_usage_limit_hold_their_ids_and_size_AGU_AC1_AC7` reads the specs' ids and sizes. |

## Verification

This session was the join of four phases that had already built and committed their rows. The phases' own runs, as their notes give them:

- Phase 1: `tests/test_antigravity_stream.py` and `tests/test_antigravity_executor.py` (`-n 0`): 43 passed.
- Phase 2: `tests/test_antigravity_classify.py` and `tests/test_antigravity_executor.py`: 87 passed.
- Phase 3: `tests/test_antigravity_shapes.py`, `tests/test_antigravity_gate.py`, `tests/test_antigravity_run.py` and `tests/test_antigravity_stream.py` passed; `tests/test_antigravity_classify.py` passed in an earlier run, before the last edits to the shapes test.
- Phase 4: no test file run (both rows are documents).

The plan's commands (the three pytest lists, `ruff check src tests`, `mypy`) were run once through the preview `tempergraph self-check`; the gate runs them again after the session.

Specs read beyond the plan's front matter (step 7): none. The phases did not search the other specs for behaviours their changes might make false, and I did not either; the plan names the two specs it implements.

## Deviations

- Phase 1 and phase 2 notes: `antigravity.py` and the classify tests were already built by an earlier visit, so source changed before that visit's test edits (SRC-B6).
- Row 2.3's `Proves` cell says `AC 7`, not a spec id (plan text, left alone); its test carries `AGU-AC1`, `AGO-AC21` and `AC 7`.
- Beyond the row text: `test_antigravity_run.py` deletes `STANDIN_AGY_EXIT` before the resume, so the clean stream exits 0; the shapes test's version and date reader takes the first README line that contains `version `, so the probe date on line 5 does not break the pairing.
- `plugins/tempergraph/docs/specs/executor-antigravity-usage-limit.spec.md` (no row names it; discovery wrote it, so discovery is at fault): `tests/test_spec_form.py` failed because the spec's first behaviour was `AGO-B18` while every criterion has the prefix `AGU`. I moved the `AGU-B1` block above `AGO-B18` and changed no text, id or criterion. `tests/test_spec_form.py`, `tests/test_spec_budget.py` and `tests/test_antigravity_classify.py` pass alone after the move.
- The first preview call failed on that test file alone. The other commands had not run then, because the gate holds long commands back when a run-first command fails.
- Row 1.1 (`tests/test_antigravity_stream.py`, proves AGU-AC1, not marked a guard): the second preview found it passed at the base, because the stream parser is unchanged. I added to `test_agu_ac1_the_recorded_quota_session_reads_as_an_error_result_and_one_unknown_step` an assertion that the read session, given the fixture's structured line and exit code 3, is `allowance_spent` with `usage_limit` true. That call does not exist at the base, so the test fails there. The row text did not ask for it. The file passes alone after the edit.
- The second preview left the three long commands to the gate and listed `ts-code-covered` leads for specs outside the plan. I did not read them: the change gives the quota outcome a class and a reset, and the leads name specs of the command, tools, workflow boundary, run settings and the overview.
- No row is left unmarked.
