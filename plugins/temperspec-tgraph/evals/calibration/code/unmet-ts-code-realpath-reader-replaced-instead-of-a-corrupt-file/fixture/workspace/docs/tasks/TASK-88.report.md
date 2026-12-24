# Code report: TASK-88

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_resume.py::test_a_corrupt_checkpoint_is_refused` |
| 1.2 | done | `Corrupt` added |
| 1.3 | done | `resume` maps it to code 4 |

## Verification

- `pytest tests/test_resume.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
