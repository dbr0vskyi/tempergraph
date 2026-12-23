# Code report: TASK-14

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_export.py::test_no_token_means_401` |
| 1.2 | done | `require_token` added |
| 1.3 | done | `/export` guarded |

## Verification

- `pytest tests/test_export.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
