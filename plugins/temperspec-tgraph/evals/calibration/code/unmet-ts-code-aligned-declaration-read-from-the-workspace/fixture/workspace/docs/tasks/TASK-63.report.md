# Code report: TASK-63

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_gate.py::test_a_declared_source_answers_and_the_command_does_not_run` |
| 1.2 | done | `declared_source` added |
| 1.3 | done | `run_gate` asks the source first |

## Verification

- `pytest tests/test_gate.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
