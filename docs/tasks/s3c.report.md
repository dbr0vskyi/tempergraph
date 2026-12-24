# Code report: s3c

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac8_a_source_loads_nothing_a_step_wrote` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac8_a_source_loads_nothing_a_step_wrote` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac13_the_source_is_handed_only_the_four_variables_and_nothing_naming_the_workspace` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac14_a_later_word_naming_a_changed_file_of_the_base_still_leaves_the_program_changed` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_isolation.py::test_osoac12_a_run_in_place_gets_no_base_layout_and_a_run_in_a_worktree_gets_one` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_outside_layout.py::test_osoac11_a_pause_keeps_the_layout_and_the_resumed_run_uses_and_removes_it` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_outside_fields.py::test_osoac15_isolation_is_written_only_when_set_read_back_and_shown_by_the_entry` |
| AC 8 | done | `plugins/tempergraph/engine/tests/test_outside_neutral.py::test_oso_ac8_to_ac15_the_note_and_the_guide_say_what_a_source_can_and_cannot_rely_on` |
| AC 9 | done | `plugins/tempergraph/engine/tests/test_outside_answer.py::test_ocr_ac11_with_no_layout_function_the_call_is_no_base_layout_and_nothing_starts` |

## Verification

- Phase 1 (`tests/test_outside_layout.py`): passed, 16 tests, run with `-n 0`; ruff check on the changed files passed.
- Phase 2 (`tests/test_outside_isolation.py`, `test_outside_fields.py`, `test_outside_answer.py`, `test_outside_fallback.py`, `test_outside_calls.py`, `test_outside_declaration.py`): passed; ruff and mypy passed.
- Phase 3 (`tests/test_shared_files.py`, `tests/test_outside_neutral.py`): passed, run with `-n 0`.
- Earlier visits: the fourteen `test_outside_*.py` files and `test_shared_files.py` passed with `-n 0`; `ruff check src tests` passed.
- This visit (owner's ruling on in-place runs): `tests/test_outside_isolation.py` (15 tests, including the new one), `tests/test_outside_neutral.py`, `tests/test_outside_layout.py`, `tests/test_spec_form.py` and `tests/test_spec_budget.py` passed with `-n 0`. Nothing else was run as a plain command.
- `cd plugins/tempergraph/engine && python -m pytest`, `ruff check src tests`, `mypy`: run once through the preview at the end of the session; the result is the gate's evidence.

## The ruling on a run in place (this visit)

The operator ruled on OSO-B8 against OSO-B9 for a run whose state root lies inside its workspace: the safe side holds. Such a run gets no base layout, no source starts, the command runs on the machine and the entry holds `no base layout`. Nothing else was designed for the place of that run's layout. What changed:

- `plugins/tempergraph/docs/specs/outside-source-origin.spec.md`: OSO-B8 (layout lies outside the workspace and the repository's top folder; scenarios for a worktree run and an in-place run, the first two old scenarios merged to stay at three), OSO-B9 (the rule is for a run whose state root lies outside its workspace and the repository's top folder; one scenario each side), OSO-B12 (second trigger: the state root lies inside the workspace or the repository's top folder; one scenario each side) and the criteria OSO-AC8, OSO-AC9 and OSO-AC12. No id added or removed. The plan edits no outside spec; the ruling asks for this edit, so it is listed here as a deviation.
- Test that decides both sides: `test_outside_isolation.py::test_osoac12_a_run_in_place_gets_no_base_layout_and_a_run_in_a_worktree_gets_one` starts at `CheckContext.run` and uses the real state root (`state_root_path`) of a scratch repository and a real `git worktree`. In place: the call is `no base layout`, no source starts, the machine runs the command, nothing is written under the state root, the workspace stays clean and the entry has no `isolation`. In the worktree: the same state root gives a layout folder outside the worktree, the source answers and the call holds `isolation` `base layout`. It would fail at the base commit (no layout exists there).
- The guide paragraph (`running-workflows.guide.md`, the one with `outside_sources`) and the change note `E0.13.0-4` say in one sentence that outside results need a run in a worktree; `test_outside_neutral.py` now asserts that sentence in both. No skill and no help text or page of `site/docs/` names the feature (searched for `outside_results`, `outside_sources`, `outside source`), so the guide, which `site/docsgen.py` publishes in `/docs/`, and the change note are the skill-and-reference text; no further file was written.
- Source file `outside_layout.py` is unchanged this visit (its refusal at line 53 already implements the ruling). Review finding 1 (a folder under the final name used with no check that the engine made it) is closed by that refusal: a folder the workspace or its repository can hold is never used, and a layout folder away from them is below a state root no step writes to (the step's workspace is the worktree).

## Related specs read against the change

The behaviours that bear on the change, with the line of their heading (all paths under `plugins/tempergraph/docs/specs/`):

- `outside-source-origin.spec.md`: OSO-B8 line 86, OSO-B9 line 94, OSO-B10 line 102, OSO-B11 line 109, OSO-B12 line 117, OSO-B13 line 125, OSO-B14 line 133, OSO-B15 line 140; criteria from line 148.
- `outside-command-results.spec.md`: OCR-B8 line 89 (source starts in the base layout with four variables), OCR-B16 line 151 (`no base layout` between `not asked` and `unavailable`), OCR-B17 line 159 (fields of run, row and entry; `isolation` is added by OSO-B15).
- `check-contract-and-command-runs.spec.md`: CHK-B12 line 66 (launch with the engine's environment; `run_command` cleans it for a source), CHK-B18 line 80 and CHK-B21 line 102 (the base checkout of a check, a different thing from the run's layout; `git.base_checkout` serves both and leaves no worktree entry, branch or ref).
- `local-observability-store.spec.md`: LOS-B19 line 148 (names `outside/`, in step with `SHARED_STATE_ROOT_FILES`, held equal by `test_shared_files.py`).
- `workspace-and-concurrency.spec.md`: WSP-B8 line 29 (the state root is the main checkout's `.tempergraph/`, also from a worktree; the new test asserts it); this is why a run in the main checkout has its state root inside its workspace.
- `worktree-mode.spec.md`: WTR-B24 line 158 (`mode` is `in_place` or `worktree`; the wording "run in place" and "run in a worktree" follows it) and WTR-B22 line 109 (lifecycle).
- `command-run-reuse.spec.md`: CRR-B6 line 72 (the `check` entry; the outside fields sit beside its list and hold no path or file content).
- `run-detail-document.spec.md`: RDD-B25 line 153 (the commands of an attempt's check carry the entry).
- `run-events.spec.md`: EVT-B12 line 84 (the `check` event with `evidence`; `isolation` is a closed word, no path).
- `security.spec.md`: SEC-B7 line 41 (launch sites: the source is started by the workflow command runner and the layout by the git reader; no new site of process start was added).
- `cause-bindings.spec.md`: BND-B8 line 83 (`filing-bindings.json` stays in the state root's top level; LOS-B19's sentence still lists it; the change touches nothing else of the spec).

No behaviour of these specs is made false by the change after the three OSO edits above.

## Deviations

- Choices inside rows: `remove_run_layouts` leaves the `outside` folder itself and removes only the run folder and its emptied workflow folder. The budget-end and failure tests patch `runner._settle` (return a budget outcome, raise) instead of driving a real cost cap.
- `test_ocr_ac5_the_bound_is_counted_against_the_seconds_left` (`test_outside_answer.py`) pre-makes the layout and passes `left_s=100.5` (was 100) in its first three calls, because the layout's seconds now come off the bound and `int()` truncation would otherwise give 74, 89 and 89. The asserted values `"75"`, `"90"` and `"90"` are unchanged.
- Fixture changes (rows 2.6 to 2.8): `go` passes `lay_out` in `test_outside_answer.py`; the closed set `WORDS` gains `no base layout` in `test_outside_answer.py`, `test_outside_fallback.py` and `test_outside_fields.py` (a membership set, widened, not weakened); `Repo.ctx` passes `outside_dir` in `test_outside_calls.py`.
- The phase notes say the new tests were written before the source but not run against the unchanged source. Whether they fail at the base commit is left to the gate.
- The tests in `test_outside_layout.py` that prove OSO-AC9, OSO-AC10 and OSO-AC11 also carry `AC 6`. No assertion changed.
- An earlier visit made `lay_out` return None when the layout folder, links followed, lies in the workspace or in the repository's top folder (review finding 1). Its tests are in `test_outside_layout.py` (`test_osoac8_a_folder_a_step_can_write_in_gives_no_layout_and_none_is_reused`, the `_state` and `_made` helpers); no assertion was weakened. Consequence, now stated in the specs: a run in the main checkout gets `no base layout` on every call.
- This visit edited `outside-source-origin.spec.md` (OSO-B8, OSO-B9, OSO-B12, OSO-AC8, OSO-AC9, OSO-AC12), which the plan says it does not edit, on the operator's ruling; it added one test (`test_outside_isolation.py`, a new import of `state_root_path`), one assertion in `test_outside_neutral.py` and one sentence each in the guide and the change note. No plan row changed and no mark moved.
- No row is left unmarked.
