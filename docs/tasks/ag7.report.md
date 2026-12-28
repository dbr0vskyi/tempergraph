# Code report: ag7

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac1_a_listed_name_or_its_paired_step_name_is_answered_with_nothing` |
| AC 2 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac3_a_never_granted_name_is_denied_though_the_list_holds_it` |
| AC 3 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac4_a_call_that_cannot_be_read_is_denied` |
| AC 4 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac7_a_decision_leaves_one_line_with_the_name_and_the_word_and_no_content` |
| AC 5 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac10_the_gatekeeper_ends_within_twenty_starts_of_a_bare_interpreter` |
| AC 6 | done | `plugins/tempergraph/engine/tests/test_antigravity_gatekeeper.py::test_agk_ac6_the_same_call_is_allowed_or_denied_by_the_file_after_allow_list` |
| AC 7 | done | `plugins/tempergraph/engine/tests/test_antigravity_records.py::test_ac8_each_spec_of_the_executor_stays_within_400_lines_and_30_720_bytes` |

## Verification

- Phase 1, `cd plugins/tempergraph/engine && python -m pytest tests/test_antigravity_gatekeeper.py -n 0 -q`: the file failed to collect before the module existed (ImportError on the module), then 43 tests passed, among them the process tests, the import list (AGK-AC9) and the start-time test at K 20 (AGK-AC10).
- Phase 2, `python -m pytest tests/test_antigravity_records.py tests/test_release_content.py tests/test_version_places.py -n 0 -q`: passed.
- `python .github/check-versions.py --base origin/main --head HEAD` (the task's fourth command, run by hand as the plan says): "version check passed for 5 plugins".
- The plan's three verification commands (the long pytest list, `mypy`, `ruff check`) are run once through the preview of the gate; their result is the gate's evidence.

## Deviations

- None from the plan's rows. Notes on the build:
  - The module reads the engine's tables through `importlib.import_module` inside the guarded decision. That call is not listed by `-X importtime`, so the AGK-AC9 test asserts that some module of the `tempergraph` package is loaded beyond the bare start, and not that `tempergraph.executors.capabilities` is listed.
  - After a failure inside the decision, the module still tries to append a `<name or -> deny` line to the log, so each decision leaves a line when the log can be written (AGK-B7); a failed log write leaves no line (AGK-B8).
  - The module has an in-process `main(argv, stdin, stdout)` entry, as the plan says; the tests that break the table import or a table read use it.
- Specs read for the check of step 7 beyond the plan's front matter: none; the change adds a module and reads no file that another spec describes.
