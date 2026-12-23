# Code report: TASK-9

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_sweep.py::test_only_archives_over_thirty_days_are_stale`; AC 1 reason: no public entry point exists for the age rule |
| 1.2 | done | `is_stale` added |
| 1.3 | done | `sweep` wired to the rule |

## Verification

- `pytest tests/test_sweep.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
