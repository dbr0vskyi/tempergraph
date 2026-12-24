# Code report: TASK-33

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_resume.py::test_status_says_running_after_resume` |
| 1.2 | done | `mark_resumed` added |
| 1.3 | done | `resume` wired to it |

## Verification

- `pytest tests/test_resume.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
