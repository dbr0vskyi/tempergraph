# Code report: TASK-36

## Rows

| Row | Status | Note |
|---|---|---|
| 1.1 | done | `tests/test_banner.py::test_the_first_line_is_the_new_banner` |
| 1.2 | done | `tests/test_banner.py::test_no_module_imports_legacy`; AC 2 reason: the criterion is about which modules import `legacy`, and no command or exported function exposes that |
| 1.3 | done | banner printed, import dropped |

## Verification

- `pytest tests/test_banner.py`: passed
- `ruff check src tests`: passed

## Deviations

- None
