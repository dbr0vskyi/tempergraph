---
task: TASK-36
complexity: simple
status: completed
specs: [docs/specs/banner.spec.md, docs/specs/conventions.spec.md]
---

# Plan: new banner, no legacy

## 0. Hand-off

- Triage note: `docs/tasks/TASK-36.triage.md`
- Hand-off: `docs/tasks/TASK-36.handoff.md`
- Specs read: `docs/specs/banner.spec.md`, `docs/specs/conventions.spec.md`
- Why this design: one small module prints the banner and holds no import of the old module

## 1. Requirements

| Req | Criteria | Statement | Spec ids |
|---|---|---|---|
| R1 | AC 1 | The first line of the output is `Report v2` | BNR-B1, BNR-AC1 |
| R2 | AC 2 | No source module imports `legacy` | BNR-B2, BNR-AC2 |

## 2. Phases

### Phase 1: Banner

Goal: print the new banner and drop every import of `legacy`
Weight: light

| Row | Kind | Req | File | Proves | Change | Completed |
|---|---|---|---|---|---|---|
| 1.1 | test | R1 | `tests/test_banner.py` | BNR-AC1 | The first line is the new banner | ✓ 2026-12-01 |
| 1.2 | test | R2 | `tests/test_banner.py` | BNR-AC2 | No source file names `legacy` | ✓ 2026-12-01 |
| 1.3 | code | R1, R2 | `src/brief/cli.py` |  | Print the new banner and drop the import of `legacy` | ✓ 2026-12-01 |

## 3. Verification

- `pytest tests/test_banner.py`
- `ruff check src tests`

| Criterion | Test | Command |
|---|---|---|
| AC 1 | `tests/test_banner.py` | `pytest tests/test_banner.py` |
| AC 2 | `tests/test_banner.py` | `pytest tests/test_banner.py` |

## 4. Docs to update

- None
