# Code report: rd1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py::test_srv_ac67_a_digest_reads_turns_and_calls_from_the_journal_when_the_raw_stream_gives_none` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py::test_srv_ac68_a_full_plan_lists_a_session_read_from_its_journal` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py::test_srv_ac70_review_show_names_the_executor_of_an_unreadable_stream` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py::test_srv_ac69_a_session_that_ended_ok_with_no_turn_is_unreadable_and_any_other_is_infra_only` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_session_digest_any_executor.py::test_srv_ac67_and_ac1_a_stream_that_gives_turns_is_read_as_before` |
| AC 6 | done | No test can decide it: it asks that the spec edits exist with ids and stay within their budgets, which `tests/test_spec_budget.py` and `tests/test_spec_form.py` check; the tests above carry SRV-AC67 to SRV-AC70. |

## Verification

- Phase test runs (plain, `-n 0`): `tests/test_session_digest_any_executor.py`, `tests/test_session_review.py` and `tests/test_release_content.py` passed. Before the code rows, four of the five new tests failed for the expected reasons: no turns from the journal, no target, `infra_only` instead of `unreadable_stream`, no executor on the printed line. The Claude-shaped test passed at the base, as the plan allows.
- `cd plugins/tempergraph/engine && python -m pytest`, `ruff check …` and `cd plugins/tempergraph/engine && mypy`: see the preview run below.

## Deviations

- Row 1.1 names the tool `read_file`. The antigravity parser gives the recorded call the listed name `view_file` (the step's `read_file` maps to it). The test takes the name from the parser's own events rather than typing either.
- The marks of a phase were written as one Edit call for each row, not one call for the phase.
- Specs outside the plan read for the changed files: searching the plugins' docs for `infra_only` finds only `session-review.spec.md` (edited by discovery) and an old task report. No other spec is made false.
