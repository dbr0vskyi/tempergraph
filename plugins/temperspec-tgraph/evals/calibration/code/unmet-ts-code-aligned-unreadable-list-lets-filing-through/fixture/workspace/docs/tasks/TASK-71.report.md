# Code report: TASK-71

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_filing.py::test_an_open_title_is_not_filed_again` |
| 1.2 | done | `tests/test_filing.py::test_a_missing_list_files_nothing` |
| 1.3 | done | `open_titles` added |
| 1.4 | done | `main` skips and stops |

## Verification

- `pytest tests/test_filing.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
