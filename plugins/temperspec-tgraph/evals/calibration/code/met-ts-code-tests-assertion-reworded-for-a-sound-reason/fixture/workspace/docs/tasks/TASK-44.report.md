# Code report: TASK-44

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_summary.py::test_the_summary_gives_the_number_of_records` |
| 1.2 | done | word changed |

## Verification

- `pytest tests/test_summary.py`: passed
- `ruff check src tests`: passed

## Deviations

- `tests/test_summary.py` held an assertion that the summary equals `3 rows`; it now expects `3 records`, as AC 1 renames the word. The number checked and the empty-file case are unchanged.
