# Code report: TASK-41

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_report.py::test_each_record_file_is_opened_once` |
| 1.2 | done | `load_all` added |
| 1.3 | done | `figures` uses it |

## Verification

- `pytest tests/test_report.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
