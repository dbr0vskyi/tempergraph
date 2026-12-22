# Code report: s3c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac8_a_source_loads_nothing_a_step_wrote` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac8_a_source_loads_nothing_a_step_wrote` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac13_the_source_is_handed_only_the_four_variables_and_nothing_naming_the_workspace` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac14_a_later_word_naming_a_changed_file_of_the_base_still_leaves_the_program_changed` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac12_a_check_call_with_no_layout_runs_on_the_machine_and_records_the_word` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_outside_layout.py::test_osoac11_a_pause_keeps_the_layout_and_the_resumed_run_uses_and_removes_it` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_outside_fields.py::test_osoac15_isolation_is_written_only_when_set_read_back_and_shown_by_the_entry` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_outside_neutral.py::test_oso_ac8_to_ac15_the_note_and_the_guide_say_what_a_source_can_and_cannot_rely_on` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_outside_answer.py::test_ocr_ac11_with_no_layout_function_the_call_is_no_base_layout_and_nothing_starts` |

## Verification

- Phase 1 (`tests/test_outside_layout.py`): passed, 16 tests, run with `-n 0`; ruff check on the changed files passed.
- Phase 2 (`tests/test_outside_isolation.py`, `test_outside_fields.py`, `test_outside_answer.py`, `test_outside_fallback.py`, `test_outside_calls.py`, `test_outside_declaration.py`): passed; ruff and mypy passed.
- Phase 3 (`tests/test_shared_files.py`, `tests/test_outside_neutral.py`): passed, run with `-n 0`.
- Join run of this visit (`test_shared_files.py`, `test_outside_layout.py`, `test_outside_isolation.py`, `test_outside_fields.py`, `test_outside_answer.py`, `test_outside_declaration.py`, `test_outside_neutral.py`, `-n 0`): 117 passed. This includes the list-equals-spec test of `test_shared_files.py`.
- Visit after the review verdict: fourteen `test_outside_*.py` files (layout, isolation, answer, fields, fallback, canary, calls, declaration, guards, base, off, probe, neutral, origin) and `test_shared_files.py` passed with `-n 0`; `ruff check src tests` passed.
- `cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests`, `mypy`: run once through the preview at the end of the session; the result is the gate's evidence.

## Deviations

- Choices inside rows: `remove_run_layouts` leaves the `outside` folder itself and removes only the run folder and its emptied workflow folder. The budget-end and failure tests patch `runner._settle` (return a budget outcome, raise) instead of driving a real cost cap.
- `test_ocr_ac5_the_bound_is_counted_against_the_seconds_left` (`test_outside_answer.py`) pre-makes the layout and passes `left_s=100.5` (was 100) in its first three calls, because the layout's seconds now come off the bound and `int()` truncation would otherwise give 74, 89 and 89. The asserted values `"75"`, `"90"` and `"90"` are unchanged.
- Fixture changes (rows 2.6 to 2.8): `go` passes `lay_out` in `test_outside_answer.py`; the closed set `WORDS` gains `no base layout` in `test_outside_answer.py`, `test_outside_fallback.py` and `test_outside_fields.py` (a membership set, widened, not weakened); `Repo.ctx` passes `outside_dir` in `test_outside_calls.py`.
- The phase notes say the new tests were written before the source but not run against the unchanged source. Whether they fail at the base commit is left to the gate.
- Specs outside the plan's front matter: the step-7 search was not done in the phases (the phase notes say so), and no behaviour found false while building. None is listed as read.
- This visit (after the gate's finding that AC 6 had no test carrying it): the comments of the tests in `test_outside_layout.py` that prove OSO-AC9, OSO-AC10 and OSO-AC11 now also carry `AC 6`, as the tests of the other criteria carry their `AC <n>`. No assertion changed; the file's 16 tests passed with `-n 0`.
- Visit after the review verdict (finding 1, blocking): a layout folder under the final name was used with no check that the engine made it, and a run in the main checkout keeps its state root (`.tempergraph/outside/…`) inside the workspace, where a step can pre-create or edit it. `lay_out` in `outside_layout.py` now returns None, so the call is `no base layout` (OSO-B8: "a tree outside the workspace"; OSO-B12: files that cannot be laid out), when the folder, links followed, lies in the workspace or in the repository's top folder, and then neither makes nor reuses a layout there. A run in a worktree (state root in the main checkout, outside the worktree) is unchanged. Consequence: an in-place run, whose state root lies in its workspace, gets `no base layout` for every call and the machine runs the command. No source file other than `outside_layout.py` changed.
- Test changes of that visit, all in `test_outside_layout.py`: the new test `test_osoac8_a_folder_a_step_can_write_in_gives_no_layout_and_none_is_reused` (carries OSO-AC8 and AC 1) plants a layout under the state root inside the repository and asserts that no layout is given and the planted file is not used; the tests that made a layout in `<repo>/.tempergraph` now use a state root beside the repository (`_state`), and the run-end tests (finished, stopped, failed, budget end, pause, killed process) make their layout in the run's real folder from a clone of the repository (`_made`), because a layout of the repository itself in its own `.tempergraph` is now refused. No assertion was weakened; each still checks the same removal or reuse.
- Not changed, for the owner: OSO-B12 lists no example for this case and the guide paragraph does not name it; the plan edits neither outside spec. Review findings 2 to 5 are not blocking and were not acted on in this visit.
- Visit after the gate's `ts-code-order` finding (phase 1): this visit changed no source file and no test file. It read the committed fix of review finding 1 (`_inside_workspace` in `outside_layout.py` and its test `test_osoac8_a_folder_a_step_can_write_in_gives_no_layout_and_none_is_reused`) and ran `tests/test_outside_layout.py` with `-n 0` (17 tests, passed). The tests of phase 1 were written first in the phase's own commit; the order finding concerned the earlier visit's edit order, which cannot be redone.
- Visit after the review verdict (in-place runs): the guide paragraph (row 3.5's file) and the change note `E0.13.0-4` (row 3.6's file) now say that a run whose state root lies inside its workspace (a run in the main checkout, not in a worktree) gets `no base layout`, because a step could write there. `tests/test_outside_neutral.py` passed with `-n 0`. No source or test file changed in this visit.
- Plan at fault, for the owner (not edited here, the plan edits neither outside spec): `outside-source-origin.spec.md` OSO-B9 says the layout is made in the state root's folder `outside`, and OSO-B8 says it is outside the workspace. For a run in the main checkout the state root (`<main checkout>/.tempergraph`) is inside the workspace, so both cannot hold and `lay_out` refuses (`no base layout`). OSO-B12 lists no example for this case. A decision is needed: state in OSO-B8/OSO-B9/OSO-B12 that such a run gets `no base layout`, or name another place for the layout of such a run.
- No row is left unmarked.
