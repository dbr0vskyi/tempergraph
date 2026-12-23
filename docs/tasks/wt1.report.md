# Code report: wt1

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `plugins/temperspec-tgraph/tests/test_reading_limit.py::test_one_row_over_the_limit_fails_with_both_numbers_and_the_remedy` |
| AC 2 | done | `plugins/temperspec-tgraph/tests/test_reading_limit.py::test_the_check_follows_the_number_the_workflow_declares` |
| AC 3 | done | `plugins/temperspec-tgraph/tests/test_reading_limit.py::test_the_preview_lists_the_same_finding_as_the_gate` |
| AC 4 | done | No public entry point shows what the prompt says to a model without a live session, so `test_reading_limit.py` compares the prompt file's sentence with the check's number. |
| AC 5 | done | `plugins/temperspec-tgraph/tests/test_reading_limit.py::test_the_reading_step_takes_twenty_rows_and_refuses_a_longer_list_unread` |
| AC 6 | done | `plugins/temperspec-tgraph/tests/test_reading_limit.py::test_a_note_with_exactly_the_limit_passes_the_form` |
| AC 7 | done | The budget, the ids and the fact count are properties of the repository's documents that no user or caller runs; `test_reading_limit.py` and `test_gate_criteria.py` read them directly. |

## Verification

The phases ran only their own test files. The three commands of the plan run once, after this report, and their result is the gate's evidence.

- `cd plugins/temperspec-tgraph && python -m pytest`: the phases ran `tests/test_reading_limit.py` (8 passed in phase 1) and `tests/test_reading_limit.py` with `tests/test_gate_criteria.py` (30 passed in phase 2)
- `python .github/check-versions.py --base origin/main --head HEAD`: not run by the phases
- `cd plugins/tempergraph/engine && python -m pytest tests/test_version_places.py tests/test_spec_form.py`: not run by the phases

The installed copy of the rules under `.claude/rules/temperspec/` was not refreshed in the session; the plan leaves it to the declared regeneration `temperspec-rules-copy`, and the test that compares the two copies is expected to fail until it has run.

## Deviations

- None

## Noted, not changed

- `plugins/temperspec-tgraph/changes/0.10.0.json`: `release.summary` still says "No behaviour of the package changes yet", which the file's `behaviour` entries contradict. It was already so before this run and no row of the plan asks to change it.

## Specs read outside the plan's list

Searched the spec folders for the check, criterion ids and list numbers that the changed files give to someone outside: `gate-readers.spec.md`, `map-unit.spec.md`, `gate-criteria.spec.md` and `overview.spec.md` of the package. The change makes none of the lines found false.
