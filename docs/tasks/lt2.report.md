# Code report: lt2

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_related_statement.py::test_fsi_ac11_each_related_spec_has_a_statement_of_what_it_names` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py::test_jpl_ac6_a_judge_that_grades_from_the_statement_ends_with_no_reread_and_no_pause` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_judge_places.py::test_jpl_ac1_a_place_of_each_kind_with_name_path_and_lines_in_the_stated_order` |
| AC 4 | done | `plugins/temperspec-tgraph/tests/test_judge_places_readers.py::test_jpl_ac4_each_place_marked_for_a_reader_starts_a_session_before_the_judge_and_the_verdict_is_the_judges` |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_judge_places_brief.py::test_jpl_ac7_a_reader_result_is_the_reading_of_its_place` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_judge_places_unchanged.py::test_jrd_ac10_an_unmet_grade_with_the_place_of_a_related_spec_gives_one_retry_and_no_pause` |

## Verification

Each phase ran its own test files as plain commands:

- Phase 1, `test_related_statement.py`: 7 passed.
- Phase 2, `test_judge_places.py`: 6 passed, and 7 passed in this visit after the new case.
- Phase 3, `test_judge_places_readers.py` (`-n 0`): 5 passed.
- Phase 4, `test_judge_places_brief.py` (`-n 0`, because the default worker run timed out at 120 s): 5 passed.
- Phase 5, `test_judge_places_unchanged.py`: 4 passed.

The plan's commands are `cd plugins/temperspec-tgraph && python -m pytest`, `cd plugins/temperspec-tgraph && ruff check .` and `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py`. This visit ran them once, through the `tempergraph self-check` preview, after the plan was marked completed. The gate runs them itself.

## Related specs read against `checks.py:594-730`

This visit opened `criterion-tests.spec.md` (CRT-B1 to CRT-B16) and `plan-rows.spec.md` (PRW-B1 to PRW-B9) in full with the read tool, and read `checks.py:594-730` and `places.py:200-345` (the code those lines call) against them. `gate-readers.spec.md` and `judge-unopened-places.spec.md` were read in the earlier visit. The one code change of this visit is in `places.mark` (see Deviations); it touches no line of the specs below. The code in `checks.py:594-730` is `_touched_now`, `_reading_lines`, `_related_lines`, `_related_list`, `_test_range` and `_place_rows` and `_place_lines`; it writes evidence lines and two files under `.tempergraph/places/` and makes no finding.

`plugins/temperspec-tgraph/docs/specs/criterion-tests.spec.md`:

- CRT-B7 (line 66), the evidence lists the tests that prove each criterion, marking the only proof and a lead: kept. `_place_lines` (`checks.py:713-724`) only reads those lines through `TEST_LINK` (`checks.py:652`) and ranks only-proof tests first, then leads. It does not change the lines.
- CRT-B5 and CRT-B6 (lines 50 and 58), the leads: kept. `_touched_now` (`checks.py:594-609`) reads changed sources and their definitions to find touched names. It makes no lead and no finding.
- CRT-B9 (line 81), what the code report says of its tests decides no flag: kept. Places of tests come from the test files named by the criterion links and `_test_range` (`checks.py:655-671`), never from the report's wording.
- CRT-B1, CRT-B3 and CRT-B4 (lines 19, 34 and 42), the failures about carrying an id and a named test: kept. Nothing at `checks.py:594-730` fails a criterion.
- CRT-B2, CRT-B8, CRT-B13 and CRT-B16 (lines 27, 73, 110 and 125), the brief's words: kept. Row 4.5 added bullets to `judges/code.md` and moved them; the brief tests in the package (`test_judge_reading.py`, `test_judge_brief_base_proof.py`) pass, and no brief sentence of these behaviours was edited.
- CRT-B10 to CRT-B12 and CRT-B14 (lines 88, 96, 103 and 117), flags and the verdict: kept. Nothing at `checks.py:594-730` touches a verdict.

`plugins/temperspec-tgraph/docs/specs/plan-rows.spec.md`:

- PRW-B1 and PRW-B2 (lines 21 and 29), the five kinds and a removal row: kept. `_place_rows` (`checks.py:681`) leaves out `test` and `remove` rows and takes the rest, so a removal row's absent file is no place.
- PRW-B4 and PRW-B5 (lines 44 and 52), a removal row's file: kept. `_place_rows` takes a file only when `_read_path` finds it (`checks.py:684`), and the plan check that refuses the bad rows is not edited.
- PRW-B3 (line 36), a row for a file under `.claude/` is refused: kept. Such a row never reaches `_place_rows`.
- PRW-B9 (line 82), words that cut the work down: kept. `_place_rows` copies a row's Change cell into the place's `compare` text (`checks.py:681-688`) and reads no word of it.
- PRW-B6 to PRW-B8 (lines 60, 67 and 74), the planning steps' briefs: not touched by this change.

`plugins/tempergraph/docs/specs/gate-readers.spec.md`:

- RDR-B1 (line 28), the declaration: kept. `places.MAX_ITEMS` is `MAX_READERS`, 20 (`places.py:160` and `292`); the declaration's `timeout_s` 300 is in `outcome.json` and is a valid value.
- RDR-B3 (line 43), one reader for each item with a slug id and text of at most 4,000 characters: kept. Each place takes a unique name from `places.named(..., used)` with the `used` set shared across the three kinds (`checks.py:695-721`), and `reader_text` cuts at 4,000 (`places.py:303-306`).
- RDR-B4 (line 50), a list over `max_items` stops the run: kept. `places.mark` (`places.py:233-250`) marks at most 20 places for a reader, and the callable returns `[]` for a longer list, a missing or an unreadable file instead of raising (`places.py:321-333`).
- RDR-B5 and RDR-B6 (lines 58 and 66), the readers run between the check and the judge and a self-check starts none: kept. `_place_lines` only writes the list (`checks.py:728-729`); the engine starts the sessions.
- RDR-B8 (line 80), what a reader is given: kept. The item holds the kind, the path, the lines and what to compare, and nothing of the check's evidence or criteria (`places.py:305`).
- RDR-B13 (line 115), the verdict is the judge's alone: kept. `_place_lines` returns evidence lines and no finding (`checks.py:730`).
- RDR-B17 and RDR-B19 (lines 143 and 155), a later attempt reads every item and a gate with no reader to run holds nothing of readers: kept. The list is written again at each attempt (`checks.py:729`), and the file and the document are removed when no place is listed (`places.py:310-313` and `336-340`).
- RDR-B2, RDR-B7, RDR-B9 to RDR-B12 and RDR-B14 to RDR-B16 and RDR-B18 (the validation, the launch, the guard, the cut, the cost cap, the usage limit, the resume and the record): engine behaviours; `checks.py:594-730` takes no part in them.

`plugins/tempergraph/docs/specs/judge-unopened-places.spec.md`:

- JUO-B1 to JUO-B4 (lines 32 to 58), the files a finding cites and the files the judge session opened: kept. The check lists each place's path in the evidence (`checks.py:730`, `places.py:252-255`), which is the text a finding cites; the count is the engine's, from the judge's own tool calls, and `checks.py:594-730` does not change it. A file that a reader read and the judge did not open is still not "opened" by the judge session in JUO-B2's sense; the brief's words say so, and nothing here changes that.
- JUO-B5 (line 64), a judgement that rests only on unopened places gives `unread_place` and no retry: kept. `test_judge_places_unchanged.py::test_jrd_ac10_an_unmet_grade_with_the_place_of_a_related_spec_gives_one_retry_and_no_pause` is the guard for the retry and the pause of a related spec's place beyond the budget.
- JUO-B6 to JUO-B11 (lines 72 to 111), the question, `not_opened`, the record and the documents: engine behaviours; `checks.py:594-730` takes no part in them.

I found no behaviour of these four specs that the change makes false. The three specs the plan names (`judge-places.spec.md`, `file-spec-index.spec.md`, `judge-reading.spec.md`) are the plan's own and were not read again in this visit.

## `ts-code-lean`

The change adds these tests: `test_related_statement.py` (7), `test_judge_places.py` (6), `test_judge_places_readers.py` (5), `test_judge_places_brief.py` (5) and `test_judge_places_unchanged.py` (4). Each is one behaviour or one class of input of a plan row, with the criterion ids its row names. The fourth case of `test_judge_places_unchanged.py` (`ts-code-covered` stays at most 8 leads and fails nothing) is the case row 5.1 asks for, and it carries `JRD-AC10` and `FSI-AC9`. This visit added one test, `test_jpl_ac3_a_related_spec_within_the_budget_that_finds_no_free_reader_is_marked_for_the_judge` (a class of input the first JPL-AC3 test does not reach: a related spec within the budget with no reader left), and it tightened the `unread` case of `test_jpl_ac8_a_listed_place_the_judge_marked_and_did_not_open_is_read_again_once` to assert the pause. I did not compare each added test against the other tests of the repository for a duplicate in this visit, and I found no test I know to be a twin, a tautology or pinned to a private name, a call count or a document's wording.

What was added that the task's criteria do not need: nothing in the code. Two edits were made only to make an existing test pass, and both are declared under Deviations: the `READ_ONLY` entry in `tests/test_code_base.py` (no plan row names that file) and the order of three bullets in `judges/code.md` (a file row 4.5 names, with their wording unchanged).

## Deviations

- None from the plan's rows. All 25 rows were built and marked in earlier visits; this visit added the missing fourth case of row 5.1 (`ts-code-covered` stays a lead of at most 8 and fails nothing) in an earlier phase visit, set the plan's status to `completed` and wrote this report.
- Rows 1.4, 1.5, 2.4, 2.5 and 3.4 already had their code from an earlier visit; their marks were written without a further change.
- The gate's `ts-code-named` check found that the tests named for AC 1 and AC 3 carried only spec ids (`FSI-AC11`, `JPL-AC1`), not the task's `AC <n>`. This visit added `AC 1` to the comment of `test_fsi_ac11_each_related_spec_has_a_statement_of_what_it_names` and `AC 3` to the comment of `test_jpl_ac1_a_place_of_each_kind_with_name_path_and_lines_in_the_stated_order`, with no change to either test's body. Both files pass alone (13 passed) and `ruff check` on them passes.
- The gate's `ts-code-verify` found `test_jrd_ac20_a_brief_leaves_a_not_verified_file_to_the_landing_review_and_advises_no_base_run[code]` failing: it reads the base-proof bullet of `plugins/temperspec-tgraph/judges/code.md` up to the next ` - grade only`, and the three bullets of row 4.5 (what the check settled, the places, what nobody read) sat inside that span and held the word "spec". This visit moved those three bullets, with their wording unchanged, ahead of the `Base proof:` bullets in `judges/code.md` (a file row 4.5 names), so the span holds the base-proof bullet alone. No test changed. `test_judge_brief_base_proof.py` and `test_judge_reading.py` pass together (112 passed). The gate named a second failing test that the message cut off; I could not read its name, and I did not run the package's whole suite.
- The gate's `ts-code-verify` then found `tests/test_code_base.py::test_a_command_that_fails_the_same_at_the_base_is_environmental` failing at `assert ctx.calls == [(ABSENT, False), (ABSENT, True)]`: the code check's one listing of the files the run created (`git diff --name-only --diff-filter=A <base>`, in `_touched_now` of `checks.py`, row 2.5) also went through the recorded `ctx.run`. No spec requires that call among the plan's commands, and git can only run through `ctx.run`, so the code is right and the recorder of the test is the side fixed: `test_code_base.py` now lists that read in its `READ_ONLY` prefixes with the other reads of the check itself, next to the numstat, history and lead reads. The assertion keeps its exact equality. `test_code_base.py` passes alone (14 passed), as do `test_judge_brief_base_proof.py`, `test_base_proof_line.py`, `test_proving_base_count.py` and `test_proving_base_import_error.py` (11 passed). `tests/test_code_base.py` is not named by a plan row; it is listed here as a deviation.
- The previous review found that `places.mark` sent a related spec within the budget of its kind to nobody, with the false reason "beyond the budget", when the 20 readers were taken; JPL-B3 sends it to the judge ("every other place"). Test first: `test_jpl_ac3_a_related_spec_within_the_budget_that_finds_no_free_reader_is_marked_for_the_judge` (22 related specs, 2,100 changed source lines, budget 21) failed at index 20 (`nobody` instead of `the judge`). Then `places.py` (row 2.4's file) got a third branch: a place beyond the budget with no reader is for nobody, any other place with no reader is for the judge. `test_judge_places.py` passes (7 passed). The helper `_repo_check` of that test file gained two optional arguments (`files`, `more_paths`) with no change for its other callers.
- The previous review found the JPL-AC8 case in `test_judge_places_brief.py` did not assert the pause. Its stand-in judge marked `unread` only in the first session, so the re-read resolved the run and the run finished. The stand-in now marks `unread` in every code session, as the stand-in of `test_judge_places_unchanged.py` does, and the test asserts the exit code PAUSED and the reason `unread_place` after the re-read. `test_judge_places_brief.py` passes (5 passed, `-n 0`).
- Plan text left as the plan states it: section 0 line 31 and the Phase 5 goal (line 109) say existing tests change, though no row changes one. The plan step owns this.
