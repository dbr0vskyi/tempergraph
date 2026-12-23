# Code report: TASK-21

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_import.py::test_a_file_with_no_header_is_refused` |
| 1.2 | done | `check_header` added |
| 1.3 | done | `import` uses the check |

## Verification

- `pytest tests/test_import.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
