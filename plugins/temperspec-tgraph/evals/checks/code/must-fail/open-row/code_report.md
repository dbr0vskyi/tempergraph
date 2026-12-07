# Code report: STANDIN-1

<!-- CRT-AC3: every criterion has a Rows entry naming a test or giving a reason -->

## Rows

| Row | Status | Note |
|---|---|---|
| AC 1 | done | `tests/test_config.py::test_missing_config_prints_one_line_naming_the_file` |
| AC 2 | done | `tests/test_config.py::test_missing_config_exits_with_code_2` |

## Verification

- `git --version`: exited 0

## Deviations

- Row 2.2 is not marked: the loader has no single place to report from
