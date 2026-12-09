# Code report: x-o1b

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_why_run_facts.py::test_sdr_ac1_a_thread_stopped_on_its_fourth_attempt_gives_its_retry_counter_with_limit_and_cause` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_why_run_facts.py::test_sdh_ac2_a_thread_stopped_on_the_fourth_attempt_gives_attempts_3_and_2_and_counts_the_older_one` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_why_run_facts.py::test_std_ac19_a_real_pause_inside_a_child_gives_the_command_that_prints_the_childs_check_output` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_why_run_facts.py::test_std_ac4_a_stopped_thread_names_the_unit_the_stop_recorded_when_a_parallel_unit_wrote_later` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_stop_document.py::test_std_ac12_the_worst_case_of_each_stop_kind_with_the_run_facts_fits_4000_characters` |

## Verification

All 28 rows of the plan (1.1-1.6, 2.1-2.6, 3.1-3.11, 4.1-4.4) are marked, and the plan's status is `completed`. The phases' own runs (plain commands, `-n 0`, only the files each phase's rows name) showed:

- Phase 1: `tests/test_stop_document.py`, `tests/test_why_verb.py`, `tests/test_why_run_facts.py`: 68 tests passed. Lint and mypy were not run in that phase.
- Phase 2: the same three files passed. `ruff check` on the three changed files was clean.
- Phase 3: `tests/test_stop_document.py` and `tests/test_why_run_facts.py` passed. `ruff check src tests` and `mypy` were clean.
- Phase 4: `tests/test_why_verb.py`, `tests/test_stop_document.py`, `tests/test_read_only_contract.py` and `tests/test_why_run_facts.py` passed. `ruff` was clean on the two edited tests.

The plan's four verification commands were run once, after the last phase, through `tempergraph self-check`. The result is in the final answer. A command the preview leaves to the gate runs after the session.

- `cd plugins/tempergraph/engine && python -m pytest tests/test_stop_document.py tests/test_why_verb.py tests/test_why_run_facts.py tests/test_spec_budget.py tests/test_contract_tables.py tests/test_read_only_contract.py`
- `cd plugins/tempergraph/engine && python -m pytest`
- `cd plugins/tempergraph/engine && ruff check src tests`
- `cd plugins/tempergraph/engine && mypy`

Specs outside the plan's front matter that I read for the changed source files (`observe/stop_document.py`, `cli/main.py`): `engine-cli.spec.md` and the guides folder, searched for `why`. No behaviour found false.

## Deviations

- Visit after a gate failure: the gate's run of `python -m pytest` failed 2 tests in 63 minutes, one of them `tests/test_command_limit_from_recorded_durations.py::test_clrd_ac6_a_check_whose_commands_got_what_remained_has_no_longer_limits`, a test that times commands against a gate limit. The run changed no source file that test reaches (only `observe/stop_document.py`, one line of `cli/main.py` and test files), so I changed no code for it; I did not run that file, as the visit may run only the files the phases' rows name. The other failing test is not named in the finding. If it fails again at the gate, the gate's own output names it. For AC 5 the named test now also carries `AC 5` in its comment.
- Spec corrected after a review finding: SDR-AC3 and the scenario under SDR-B5 in `plugins/tempergraph/docs/specs/stop-document-run-facts.spec.md` said `run.segment` is 2 after one resume. A real run writes 1 (0 at the start, +1 per resume), and SDR-B5 says to give the segment as the detail document does (RDD-B7). The scenario now says the first segment is numbered 0 and `run.segment` is 1 after one resume, and SDR-AC3 says 1; no behaviour sentence changed. `test_sdr_ac3_...` already asserts the detail document's value, 1, and compares `run.segment` with it. This spec edit is outside the plan's code rows, made at the reviewer's instruction.
- Phase 1: the `_unit_item` change (row 1.3) and the new STD-AC4 tests (row 1.6) were written in one pass, so those tests were not seen failing first. Phase 4: the added tests for rows 4.1 and 4.2 were not run red first, because `stop_document.py` already held the code from the earlier attempt.
- Phase 2: the judged text line always prints the not-applicable count, even 0, so the same-facts check finds every JSON leaf in the text. The child tests rewrite the fixture child's `__init__.py` to add a check that runs `git status`.
- Phase 3: a `COUNTED` tuple (`LISTS` plus budgets, earlier, units, events) prints the left-out counts so the phase-3 tests hold; row 4.4 then moved the four names into `LISTS`, `_holder` and `_item` for `fit` to trim. `_attempt` now returns `(attempt, older count)`, and `assemble` takes `recs=None` for an unreadable log.
- Candidate issue, not built: a map item's check folder (`checks/<unit>.<item>/<attempt>`) differs from the folder `logs --session` reads (`checks/<unit>/<attempt>`), so the command given for a map item's check output may not print it. No criterion asks for it.
- `why.sh` is not in this repository, so no row removes a file; the operator removes it at merge (A3 of the triage note).
