# Code report: us1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_oss_ac6_a_call_cut_at_its_bound_is_followed_by_a_call_given_more_never_above_the_declared_bound` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_outside_room_preview.py::test_oss_ac8_the_preview_names_a_source_the_limit_cannot_hold_and_the_gate_records_the_call` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_outside_answer.py::test_ocr_ac4_the_source_starts_once_with_the_command_commit_tree_and_whole_seconds` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_outside_cut_call.py::test_oss_ac7_a_call_cut_at_its_bound_leaves_its_row_on_every_path` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_outside_source_seconds.py::test_the_spec_is_sound_in_form` |

## Verification

- `cd plugins/tempergraph/engine && python -m pytest`: not run plainly in this visit; it is run once through the preview and then by the gate. The phases' own runs: phase 1 `tests/test_outside_source_seconds.py` and `tests/test_outside_answer.py` passed; phase 2 `tests/test_outside_cut_call.py`, `tests/test_outside_calls.py`, `tests/test_outside_fallback.py` and `tests/test_outside_source_seconds.py` passed, with `ruff check` and `mypy` clean; phase 3 `tests/test_outside_room_preview.py` (2 tests) passed and both failed before the code change, `ruff check` on `src` and that file clean.
- `cd plugins/tempergraph/engine && ruff check src tests`: clean in phases 2 and 3 on the files they changed; the whole run is the preview's.
- `cd plugins/tempergraph/engine && mypy`: clean in phase 2; not run in phases 1 and 3; the whole run is the preview's.

## Deviations

- The test of row 1.2 (OSS-AC6) uses scaled-down numbers (a 0.8 s answer, bounds of 4 s and 2 s, given 1 s then 2 s) so the stand-in source sleeps 1 to 2 s and not more than 100 s; the behaviours proved are the same (growth after a cut, and the cap at the declared bound). Cut-call rows are carried from the reuse store into a thread folder by a test helper.
- The no-time-left and not-started cases of row 2.1 cannot be reached by timing alone: the test shrinks `deadline_at` from the outside-record callback for the first and patches `run_command` for the second.
- Row 2.3 also added `CheckContext._cut_row` in `run/checks.py`, called on the spent-turn, no-time-left and not-started returns.
- Phase 3 added a `CheckContext._mark` helper in `run/checks.py` that the spent, machine-run and left-to-the-gate paths share, so the fields are applied in one place (rows 3.5 and 2.3 both use it); the marks of phase 3's rows were written in two edits (3.1 to 3.2, then 3.3 to 3.7).
- Phase 2's note that "row 3.5's edit of `_run_here` was not made" means it was left to phase 3, which made it; all rows of the plan are marked.
- Review finding 1 (`run/outside.py:64`, `math.ceil` gives a fractional `bound_s` such as 15.5 the 16 s) is not changed in code. The owner answered G5 and U2 with option a (the seconds given are rounded up to whole seconds, at least 1, and the source is told the same number), and its "If wrong" line names this cost: a source is given up to one second more than its bound. OCR-B7 and OSS-AC2 state 15.5 giving 16 s, and OSS-AC6 caps at the declared `bound_s` rounded up. Rounding down would break those behaviours and the 0.4 s case of AC 3. Criterion 1's "never more than the declared bound" is read with that owner decision; if the owner wants the strict cap, the decision G5/U2 and OCR-B7 are reopened upstream, not the code alone.
- Specs read for step 7 besides the plan's: `check-contract-and-command-runs.spec.md` (CHK-B17, the preview's printed result; the new line sits beside the preview's other lines, so it is not made false) and a search of the spec folder for "no room", `TEMPERGRAPH_OUTSIDE_SECONDS` and "usual time" (only `outside-command-results.spec.md`, already in the plan's front matter, and the README index). No spec behaviour found false.
