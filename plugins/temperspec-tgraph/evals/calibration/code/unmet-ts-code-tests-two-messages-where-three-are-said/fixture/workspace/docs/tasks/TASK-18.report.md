# Code report: TASK-18

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_send.py::test_a_failed_message_is_marked_failed` |
| 1.2 | done | loop continues after an error |
| 1.3 | done | states written back |

## Verification

- `pytest tests/test_send.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
